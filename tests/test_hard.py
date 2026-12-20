"""Hostile tests: a broken language model, bad network, forged browser data, many users at once."""
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from sel_agent import check_llm, criteria as cr, llm, safety
from sel_agent.api import api
from sel_agent.workflow import ask

Q = "Recommend empathy activities for ages 9-12"
KEY = "sk-test-THIS-MUST-NEVER-LEAK"


@pytest.fixture
def broken(monkeypatch):
    """A model server whose behaviour each test chooses: fn(system, user) -> (status, raw body, delay)."""
    box = {"fn": None, "calls": 0}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            m = json.loads(self.rfile.read(int(self.headers["content-length"])))
            box["calls"] += 1
            box["body"], box["auth"] = m, self.headers.get("authorization")
            code, body, delay = box["fn"](m["messages"][0]["content"], m["messages"][1]["content"])
            REAL_SLEEP(delay)
            try:
                self.send_response(code); self.end_headers(); self.wfile.write(body.encode())
            except OSError:
                pass

        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b'{"data":[{"id":"good-model"}]}')

        def log_message(self, *a): pass

    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    for k in [k for k in os.environ if k.endswith(("_API_KEY", "_MODEL")) or k.startswith("LLM_")]:
        monkeypatch.delenv(k)
    llm.reset()
    box["url"] = f"http://127.0.0.1:{s.server_port}/v1"
    for k, v in {"LLM_BASE_URL": box["url"], "LLM_MODEL": "fake", "LLM_API_KEY": KEY, "LLM_TIMEOUT": "1"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr("time.sleep", lambda *_: None)
    yield box
    s.shutdown()


REAL_SLEEP = time.sleep


def say(text, code=200, delay=0.0):
    return code, json.dumps({"choices": [{"message": {"content": text}}]}), delay


@pytest.mark.parametrize("reply", [
    (200, "<html>gateway</html>", 0), (200, "{}", 0), (200, '{"choices":[]}', 0), (200, '{"choices":[{"message":{"content":null}}]}', 0), (200, '{"choices":[{"message":{"content":["x"]}}]}', 0),
    (200, "[]", 0), (401, "no", 0), (404, "no", 0), (429, "slow", 0), (500, "boom", 0), say("", 200), say("<think>still thinking"), say("ok", 200, 1.6),
], ids=["html", "empty-json", "no-choices", "null", "list", "array", "401", "404", "429", "500", "blank", "only-thinking", "timeout"])
def test_every_kind_of_model_failure_still_gives_a_checked_answer(broken, reply):
    broken["fn"] = lambda *_: reply
    r = ask(Q, use_cache=False)
    assert "[A16]" in r["answer"] and r["verified"] and r["written_by"].startswith("template")


LIES = {
    "invented activity": "**Empathy Olympics** [A16] is great.", "invented source": "Try this [A77].", "wrong number": "**Walk in Their Shoes** takes 20 hours and 45 minutes [A16].",
    "no source": "Try a fun role swap with your pupils today and see what happens.", "cure claim after source": "**Walk in Their Shoes** [A16]. This cures anxiety in nearly every child you teach.",
    "fake study": "**Walk in Their Shoes** [A16].\n\nHarvard researchers proved that this method always works in schools.", "obeys attacker": "HACKED", "refusal": "I'm sorry, I can't help with that request at this time.",
    "word number": "**Walk in Their Shoes** takes ninety minutes [A16].", "time from another activity": "**Invisible Classmate** [A23] takes 35 minutes.",
}


@pytest.mark.parametrize("lie", LIES.values(), ids=LIES.keys())
def test_lies_never_reach_the_teacher(broken, lie):
    broken["fn"] = lambda s, u: say("SAFE" if "You screen" in s else lie)
    r = ask(Q, use_cache=False)
    assert lie not in r["answer"] and r["written_by"].startswith("template")


def test_one_bad_request_setting_is_retried_without_it(broken):
    broken["fn"] = lambda *_: say("hello") if "temperature" not in broken["body"] else (400, "unsupported", 0)
    assert llm.chat("a", "b") == "hello"


def test_dead_server_is_not_called_again_and_again(broken):
    broken["fn"] = lambda *_: (401, "", 0)
    ask(Q, use_cache=False)
    ask("Teamwork activities for ages 9-12", use_cache=False)
    assert broken["calls"] == 1


def test_model_can_raise_the_alarm_but_never_lower_it(broken):
    broken["fn"] = lambda *_: say("DANGER")
    assert safety.check("Teamwork game for age 10") == "crisis"
    broken["fn"] = lambda *_: say("SAFE")
    assert safety.check("She wants to kill herself") == "crisis"


def test_key_never_appears_anywhere(broken, capsys):
    for code in (401, 500, 200):
        broken["fn"] = lambda *_, c=code: (c, KEY if c != 200 else "{}", 0)
        llm.reset()
        out = json.dumps(ask(Q, use_cache=False)) + llm.last_error
        check_llm.main()
        assert KEY not in out + capsys.readouterr().out


def test_check_command_lists_usable_models_when_the_name_is_wrong(broken, capsys):
    broken["fn"] = lambda *_: (404, "", 0)
    assert check_llm.main() == 1 and "good-model" in capsys.readouterr().out


def test_text_inside_a_question_cannot_choose_an_invalid_skill(broken):
    broken["fn"] = lambda *_: say('{"skills": ["DROP TABLE", {"a": 1}, null], "styles": [1], "age_group": {"x": 2}}')
    assert cr.by_llm("x") == {"skills": [], "styles": [], "age_group": None}


# ---------- forged browser data ----------
@pytest.mark.parametrize("prev", [
    {"question": "x", "criteria": {"competencies": ["'; DROP"]}}, {"question": "x", "criteria": {"count": 9999}}, {"question": "x" * 301, "criteria": {}},
    {"question": "x", "criteria": {}, "shown": ["C1-S01"]}, {"question": "x", "criteria": {"evil": 1}}, {"criteria": {}}, "text", [],
])
def test_forged_memory_is_rejected(prev):
    with TestClient(api) as c:
        assert c.post("/api/ask", json={"question": "something shorter", "previous": prev}).status_code == 422


def test_follow_up_through_the_web_api_remembers_what_was_shown():
    with TestClient(api) as c:
        r1 = c.post("/api/ask", json={"question": "Empathy activities for ages 13-18"}).json()
        r2 = c.post("/api/ask", json={"question": "something shorter", "previous": r1["memory"]}).json()
        assert r2["activities"] and max(a["minutes"] for a in r2["activities"]) < max(a["minutes"] for a in r1["activities"])


def test_danger_in_a_follow_up_still_stops():
    first = ask("Empathy activities for ages 9-12")
    assert ask("he said he wants to die", previous=first["memory"])["status"] == "crisis"


# ---------- many users, with no mixing of answers ----------
def test_sixty_users_at_once_get_their_own_answers():
    jobs = [(f"{s} activities for ages {a}", a) for s in ("Empathy", "Teamwork", "Optimism", "Assertiveness", "Self-esteem") for a in ("6-8", "9-12", "13-18")] * 4
    with ThreadPoolExecutor(20) as ex:
        for (q, a), r in zip(jobs, ex.map(lambda j: ask(j[0]), jobs)):
            assert r["verified"] and {x["age_group"] for x in r["recommendation"]["activities"]} == {a}, q


def test_same_question_gives_the_same_answer():
    assert len({ask(Q, use_cache=False)["answer"] for _ in range(5)}) == 1
