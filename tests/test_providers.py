"""Any key, any provider: choosing, switching, mix-ups and renamed models. Uses pretend servers only."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from sel_agent import llm
from sel_agent.workflow import ask


@pytest.fixture
def world(monkeypatch):
    """One pretend server per provider. world[name] = {"reply": fn(model)->(code, text), "models": [...], "seen": [(key, model)]}"""
    w, servers = {}, []
    for name, known in list(llm.KNOWN.items()):
        box = w[name] = {"reply": lambda m, n=name: (200, f"hi from {n}"), "models": [known[2]], "seen": []}

        class H(BaseHTTPRequestHandler):
            b = box

            def send(self, code, obj):
                self.send_response(code); self.end_headers(); self.wfile.write(json.dumps(obj).encode())

            def do_GET(self): self.send(200, {"data": [{"id": m} for m in self.b["models"]]})

            def do_POST(self):
                m = json.loads(self.rfile.read(int(self.headers["content-length"])))["model"]
                self.b["seen"].append((self.headers.get("authorization"), m))
                code, text = self.b["reply"](m)
                self.send(code, {"choices": [{"message": {"content": text}}]} if code == 200 else {"error": text})

            def log_message(self, *a): pass
        s = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        servers.append(s)
        monkeypatch.setitem(llm.KNOWN, name, (known[0], f"http://127.0.0.1:{s.server_port}", *known[2:]))
    monkeypatch.setattr("time.sleep", lambda *_: None)
    yield w
    for s in servers:
        s.shutdown()


@pytest.mark.parametrize("name,key", [("gemini", "AIzaTEST"), ("groq", "gsk_TEST"), ("grok", "xai-TEST")])
def test_one_key_is_enough(world, monkeypatch, name, key):
    monkeypatch.setenv(llm.KNOWN[name][0], key)
    assert llm.chat("s", "u") == f"hi from {name}" and world[name]["seen"] == [(f"Bearer {key}", llm.KNOWN[name][2])]


@pytest.mark.parametrize("line,key,real", [("GROQ_API_KEY", "xai-TEST", "grok"), ("XAI_API_KEY", "gsk_TEST", "groq"), ("LLM_API_KEY", "AIzaTEST", "gemini"), ("OPENAI_API_KEY", "sk-or-TEST", "openrouter")])
def test_key_on_the_wrong_line_goes_to_its_real_owner_only(world, monkeypatch, line, key, real):
    monkeypatch.setenv(line, key)
    world["openrouter"]["models"] = ["openai/gpt-oss-120b"]
    assert llm.chat("s", "u") == f"hi from {real}"
    assert not any(world[n]["seen"] for n in world if n != real)


@pytest.mark.parametrize("code", [401, 402, 403, 429, 500])
def test_next_provider_takes_over(world, monkeypatch, code):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaTEST"); monkeypatch.setenv("GROQ_API_KEY", "gsk_TEST")
    world["gemini"]["reply"] = lambda m: (code, "no")
    assert llm.chat("s", "u") == "hi from groq" and llm.last_used.startswith("groq")
    n = len(world["gemini"]["seen"])
    llm.chat("s", "u")
    assert len(world["gemini"]["seen"]) == n                        # the failing one is left alone for a while


def test_each_provider_only_sees_its_own_key(world, monkeypatch):
    keys = {"gemini": "AIzaA", "groq": "gsk_B", "grok": "xai-C"}
    for n, k in keys.items():
        monkeypatch.setenv(llm.KNOWN[n][0], k); world[n]["reply"] = lambda m: (500, "x")
    assert llm.chat("s", "u") is None and all(n in llm.last_error for n in keys)
    for n, k in keys.items():
        assert {a for a, _ in world[n]["seen"]} == {f"Bearer {k}"} and k not in llm.last_error


def test_order_can_be_changed(world, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaTEST"); monkeypatch.setenv("XAI_API_KEY", "xai-TEST"); monkeypatch.setenv("LLM_ORDER", "grok, gemini")
    assert llm.chat("s", "u") == "hi from grok"


@pytest.mark.parametrize("code,msg", [(404, "not found"), (400, "model is decommissioned")])
def test_renamed_model_is_replaced_by_the_newest_one(world, monkeypatch, code, msg):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaTEST")
    world["gemini"].update(models=["models/gemini-4.2-flash", "models/gemini-4.10-flash-image", "models/gemini-3.9-flash"], reply=lambda m: (200, "ok") if m == "gemini-4.2-flash" else (code, msg))
    assert llm.chat("s", "u") == "ok" and "gemini-4.2-flash" in llm.last_used


def test_model_can_be_chosen_by_hand(world, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_TEST"); monkeypatch.setenv("GROQ_MODEL", "my/model")
    llm.chat("s", "u")
    assert world["groq"]["seen"][0][1] == "my/model"


def test_no_key_means_no_calls(world):
    assert not llm.enabled() and llm.chat("s", "u") is None
    assert ask("Empathy activities for ages 9-12", use_cache=False)["verified"]


def test_whole_agent_survives_losing_its_provider_half_way(world, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaTEST"); monkeypatch.setenv("GROQ_API_KEY", "gsk_TEST")
    world["gemini"]["reply"] = lambda m: (200, "SAFE") if len(world["gemini"]["seen"]) == 1 else (429, "limit")
    world["groq"]["reply"] = lambda m: (200, "**Walk in Their Shoes** takes 35 minutes [A16].")
    r = ask("Recommend empathy activities for ages 9-12", use_cache=False)
    assert r["written_by"].startswith("llm: groq") and r["verified"]
