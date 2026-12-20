"""One small client for many AI providers: Gemini, Grok, Groq, OpenAI, OpenRouter, Claude, Ollama or any other
OpenAI-compatible server. It needs only `httpx`, so you can copy this file into other projects.

    from llm import chat
    chat("You are helpful.", "Hello")      # returns text, or None if no provider could answer

Add one or more keys as environment variables (see env.txt). Providers are tried in order, and if one
fails, the next one takes over. A key is only ever sent to its own provider, and never printed.
"""
import os
import re
import threading
import time
from dataclasses import dataclass

import httpx

# name: (key variable, address, usual model, pattern to pick a newer model if that one is gone, how its keys start)
KNOWN = {
    "gemini": ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai", "gemini-3.8-flash", r"^gemini-[\d.]+-flash$", "AIza"),
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b", r"^openai/gpt-oss-\d+b$", "gsk_"),
    "grok": ("XAI_API_KEY", "https://api.x.ai/v1", "grok-4.7", r"^grok-[\d.]+$", "xai-"),
    "openai": ("OPENAI_API_KEY", "https://api.openai.com/v1", "", r"^gpt-[\d.]+(-mini)?$", ""),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1", "", r"^openai/gpt-oss-\d+b$", "sk-or-"),
    "claude": ("ANTHROPIC_API_KEY", "https://api.anthropic.com/v1", "", r"^claude-(sonnet|haiku)[\w-]*$", "sk-ant-"),
}


@dataclass(frozen=True)
class Provider:
    name: str
    url: str
    key: str
    model: str
    newer: str = ""


last_error = ""                        # a short reason, safe to show
last_used = ""                         # e.g. "gemini (gemini-3.8-flash)"
_paused: dict[str, float] = {}         # provider -> do not call again before this time
_found: dict[str, str] = {}            # provider -> model picked automatically
_lock = threading.Lock()


def reset() -> None:
    global last_error, last_used
    last_error = last_used = ""
    _paused.clear()
    _found.clear()


def _owner(key: str) -> str | None:
    """Grok and Groq are easy to mix up. Most keys show who made them by how they start."""
    return next((n for n, k in KNOWN.items() if k[4] and key.startswith(k[4])), None)


def providers() -> list[Provider]:
    env = lambda k: os.getenv(k, "").strip().strip("\"'")
    out: dict[str, Provider] = {}
    for name, (var, *_rest) in KNOWN.items():
        if key := env(var):
            real = _owner(key) or name
            _, url, model, newer, _ = KNOWN[real]
            out.setdefault(real, Provider(real, url, key, env(f"{real.upper()}_MODEL") or model, newer))
    url, key, model = env("LLM_BASE_URL"), env("LLM_API_KEY"), env("LLM_MODEL")
    if url and model:                                  # any other server, for example Ollama
        out["custom"] = Provider("custom", url.rstrip("/"), key, model)
    elif key and not url and (real := _owner(key)):    # one key and nothing else: recognise it
        _, url, usual, newer, _ = KNOWN[real]
        out.setdefault(real, Provider(real, url, key, model or usual, newer))
    order = [x.strip().lower() for x in env("LLM_ORDER").split(",") if x.strip()]
    return sorted(out.values(), key=lambda p: order.index(p.name) if p.name in order else len(order))


def enabled() -> bool:
    return bool(providers())


def _timeout() -> float:
    try:
        return max(1.0, float(os.getenv("LLM_TIMEOUT", "30")))
    except ValueError:
        return 30.0


def _headers(p: Provider) -> dict:
    return {"Authorization": f"Bearer {p.key}"} if p.key else {}


def models(p: Provider) -> list[str]:
    """Model names this key may use."""
    try:
        r = httpx.get(f"{p.url}/models", headers=_headers(p), timeout=_timeout())
        return sorted(str(m["id"]).removeprefix("models/") for m in r.json()["data"]) if r.status_code == 200 else []
    except (httpx.HTTPError, httpx.InvalidURL, KeyError, TypeError, ValueError):
        return []


def _newest(p: Provider) -> str:
    """Names change often. If ours is gone, take the highest version that matches this provider's pattern."""
    fit = [m for m in models(p) if p.newer and re.match(p.newer, m)]
    return max(fit, key=lambda m: [float(x) if x.count(".") < 2 else 0 for x in re.findall(r"\d+(?:\.\d+)?", m)], default="")


def call(p: Provider, system: str, user: str, max_tokens: int = 3000) -> tuple[str | None, str]:
    """Asks one provider. Returns (text, "") or (None, reason)."""
    model = _found.get(p.name) or p.model
    if not model:
        model = _found[p.name] = _newest(p)
        if not model:
            return None, f"No model chosen. Set {p.name.upper()}_MODEL in env.txt."
    extra = {"temperature": 0, "max_tokens": max_tokens}     # generous: some models think before they answer
    searched, tries = False, 0
    while True:
        body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], **extra}
        try:
            r = httpx.post(f"{p.url}/chat/completions", headers=_headers(p), json=body, timeout=_timeout())
        except httpx.TimeoutException:
            return None, "It took too long to answer."
        except (httpx.HTTPError, httpx.InvalidURL, UnicodeEncodeError):
            return None, "Could not be reached. Check the address, the key and your internet."
        bad_key = r.status_code == 401 or (r.status_code in (400, 403) and "api key" in r.text.lower())
        if bad_key:
            return None, "The key was not accepted."
        if r.status_code in (400, 404) and not searched and "model" in r.text.lower() or r.status_code == 404 and not searched:
            searched = True
            if (new := _newest(p)) and new != model:
                model = _found[p.name] = new
                continue
        if r.status_code == 400 and extra:                   # some models refuse these settings
            extra = {}
            continue
        if r.status_code in (429, 500, 502, 503) and tries < 1:
            tries += 1
            try:
                wait = float(r.headers.get("retry-after", 1))
            except ValueError:
                wait = 1
            if wait <= 5:
                time.sleep(wait)
                continue
        if r.status_code != 200:
            return None, {400: "It refused the request.", 402: "This account has no credit.", 403: "This key may not use this model.", 404: f"Model '{model}' was not found.",
                          429: "The usage limit is reached."}.get(r.status_code, f"It answered with error {r.status_code}.")
        try:
            text = r.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError):
            return None, "It sent something unreadable."
        text = re.sub(r"<think>.*?(</think>|$)", "", text, flags=re.S).strip() if isinstance(text, str) else ""
        return (text, "") if text else (None, "It sent an empty answer.")


def chat(system: str, user: str, max_tokens: int = 3000) -> str | None:
    """Tries each provider in order. Never raises: None means nobody could answer."""
    global last_error, last_used
    problems = []
    for p in providers():
        if time.monotonic() < _paused.get(p.name, 0):
            continue
        text, why = call(p, system, user, max_tokens)
        if text is not None:
            with _lock:
                last_error, last_used = "", f"{p.name} ({_found.get(p.name) or p.model})"
            return text
        problems.append(f"{p.name}: {why}")
        _paused[p.name] = time.monotonic() + (300 if "key" in why or "credit" in why else 20)
    if problems:
        last_error = " ".join(problems)
    return None
