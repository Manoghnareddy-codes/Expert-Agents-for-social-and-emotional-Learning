import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

from sel_agent import criteria as cr, llm, safety
from sel_agent.agents import profiler, researcher
from sel_agent.agents.writer import verify
from sel_agent.api import api
from sel_agent.cache import SemanticCache
from sel_agent.graph_store import knowledge
from sel_agent.workflow import ask


@pytest.fixture
def fake_llm(monkeypatch):
    """A pretend LLM server that returns the replies we queue. Lets us test LLM code for free."""
    replies, seen = [], []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
            if "You screen messages" in seen[-1]["messages"][0]["content"]:   # the safety layer
                seen.pop()
                r = "SAFE"
            else:
                r = replies.pop(0) if replies else None
            self.send_response(200 if r is not None else 500)
            self.end_headers()
            if r is not None:
                self.wfile.write(json.dumps({"choices": [{"message": {"content": r}}]}).encode())

        def log_message(self, *a): pass

    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    for k in [k for k in os.environ if k.endswith(("_API_KEY", "_MODEL")) or k.startswith("LLM_")]:
        monkeypatch.delenv(k)
    llm.reset()
    monkeypatch.setenv("LLM_BASE_URL", f"http://127.0.0.1:{s.server_port}/v1")
    monkeypatch.setenv("LLM_MODEL", "fake")
    monkeypatch.setattr("time.sleep", lambda *_: None)
    yield replies, seen
    s.shutdown()


# ---------- criteria ----------
@pytest.mark.parametrize("text,age", [("for ages 9-12", "9-12"), ("7 year olds", "6-8"), ("grade 5", "9-12"), ("class 9 students", "13-18"),
                                      ("third grade", "6-8"), ("teenagers", "13-18"), ("a 12 minute game", None), ("in 15 minutes", None)])
def test_age(text, age):
    assert cr.find_age(text) == age


def test_number_inside_minutes_is_not_a_count():
    c = cr.extract("Short optimism exercise under 30 minutes for 15 year olds")
    assert c.max_minutes == 30 and not c.count_asked


def test_losing_a_game_is_not_a_request_for_a_game():
    assert cr.extract("My 8 year olds scream when they lose a game").strategies == []
    assert cr.extract("Suggest a game for teamwork").strategies == ["gamification"]


# ---------- graph safety ----------
def test_student_data_is_not_in_the_llm_graph():
    assert "Student" not in knowledge().schema["nodes"]
    assert "PREFERS" not in knowledge().schema["rels"]


def test_database_is_read_only():
    with pytest.raises(Exception):
        knowledge().conn.execute("CREATE (:Strategy {id:'x'})")


def test_profile_has_no_student_ids():
    for c in profiler.class_list():
        assert "-S" not in json.dumps(profiler.profile(c["id"]))


# ---------- safety gate ----------
def test_crisis_stops_before_any_agent():
    r = ask("My student says he wants to hurt himself, suggest an activity")
    assert r["status"] == "crisis" and len(r["trace"]) == 1


def test_training_question_is_not_a_crisis():
    assert safety.check("What should a teacher do if a student talks about self-harm?") == "ok"


# ---------- programmes ----------
def test_programme_puts_preparation_first():
    before = {(r["a"], r["b"]) for r in knowledge().rows("MATCH (x:Activity)-[:PREPARES_FOR]->(y:Activity) RETURN x.id AS a, y.id AS b")}
    for cid in ("C1", "C2", "C3", "C4"):
        ids = [a["id"] for a in ask("Build a 5 session programme for the needs of my class", cid, use_cache=False)["recommendation"]["activities"]]
        assert len(ids) == len(set(ids)) == 5
        assert not [(a, b) for i, b in enumerate(ids) for a in ids[i + 1:] if (a, b) in before]


# ---------- cache ----------
def test_cache_reuses_same_question_but_never_mixes_ages():
    q = "Recommend empathy activities for ages {}"
    ask(q.format("9-12"))
    assert ask(q.format("9-12"))["cached"]
    r = ask(q.format("6-8"))
    assert not r["cached"] and all(a["age_group"] == "6-8" for a in r["recommendation"]["activities"])


def test_cache_size_is_limited():
    c = SemanticCache(size=2)
    for i in range(5):
        c.put("hello", str(i), {})
    assert len(c.items) == 2


# ---------- without an LLM, ask instead of guessing ----------
def test_unclear_need_offers_choices():
    r = ask("Grade 4 pupils quit as soon as the maths gets difficult", use_cache=False)
    assert len(r["recommendation"]["options"]) == 4 and not r["recommendation"]["activities"]


# ---------- LLM paths, tested with the pretend server ----------
def test_llm_infers_the_skill_and_bad_ids_are_dropped(fake_llm):
    replies, _ = fake_llm
    replies += ['Sure! {"skills": ["telepathy", "empathy"], "styles": "x", "age_group": "99"}']
    r = ask("A 12 year old group laughs when someone cries. What lesson can help?", use_cache=False)
    assert r["criteria"]["competencies"] == ["empathy"] and r["verified"]


def test_invented_activity_is_rejected_then_repaired(fake_llm):
    replies, seen = fake_llm
    replies += ["Try **Empathy Olympics** [A99].", "Try **Walk in Their Shoes** [A16], which takes 35 minutes [A16]."]
    r = ask("Recommend empathy activities for ages 9-12", use_cache=False)
    assert r["written_by"].endswith("(try 2)") and "A99" in seen[1]["messages"][1]["content"]


def test_two_bad_answers_fall_back_to_the_plain_one(fake_llm):
    replies, _ = fake_llm
    replies += ["Use [A99].", "Studies show 87% improvement [A16]."]
    r = ask("Recommend empathy activities for ages 9-12", use_cache=False)
    assert "87" not in r["answer"] and r["verified"] and r["written_by"].startswith("template")


def test_llm_outage_still_gives_an_answer(fake_llm):
    assert "[A16]" in ask("Recommend empathy activities for ages 9-12", use_cache=False)["answer"]


def test_text_to_cypher_repairs_itself(fake_llm):
    replies, seen = fake_llm
    replies += ["MATCH (a:Activity)-[:TEACHES]->(c:Competency) RETURN a.name", "```cypher\nMATCH (a:Activity) RETURN a.title, a.minutes ORDER BY a.minutes DESC LIMIT 1\n```"]
    f = researcher.text_to_cypher("Which activity takes the most time?")
    assert f["attempts"] == 2 and f["rows"][0]["a.minutes"] == 60 and "TEACHES" in seen[1]["messages"][1]["content"]


def test_text_to_cypher_gives_up_after_three(fake_llm):
    replies, seen = fake_llm
    replies += ["MATCH (a:Activity) DELETE a"] * 5
    assert researcher.text_to_cypher("x") is None and len(seen) == 3


# ---------- verifier ----------
def test_verifier():
    ev = {"A01": "Title. Takes 10 minutes."}
    assert not verify("**Title** [A01] takes 10 minutes.", ev)
    assert verify("**Title** [A01] takes 12 minutes.", ev)
    assert verify("Good idea.", ev)
    assert verify("**Title** [A01].\n\nThis method also cures anxiety in every child.", ev, strict=True)


# ---------- web ----------
def test_api():
    with TestClient(api) as c:
        assert c.get("/").status_code == 200
        assert len(c.get("/api/status").json()["classes"]) == 4
        assert c.post("/api/ask", json={"question": "How is my class doing?", "class_id": "C1"}).json()["profile"]["id"] == "C1"
        assert c.post("/api/ask", json={"question": "hello", "class_id": "ZZ"}).status_code == 404
        assert c.post("/api/ask", json={"question": ""}).status_code == 422
