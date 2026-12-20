"""Checks every AI key in env.txt. Run: python -m sel_agent.check_llm
Your keys are never printed."""
import time

from . import config, criteria, llm, safety   # noqa: F401  (config loads env.txt)
from .agents import researcher
from .workflow import ask


def main() -> int:
    found = llm.providers()
    if not found:
        print("No key found. Put at least one key in env.txt and save it. The app still works without one.")
        return 1
    good = 0
    for p in found:
        t = time.perf_counter()
        text, why = llm.call(p, "Reply with one word.", "Say hello")
        good += text is not None
        print(f"{'OK' if text else 'FAILED':<8}{p.name:<12}{llm._found.get(p.name) or p.model or 'no model':<28}{f'{time.perf_counter() - t:.1f} s' if text else why}")
        if not text and "odel" in why and (names := llm.models(p)):
            print("        This key can use: " + ", ".join(names[:25]) + f"\n        Put one in env.txt as {'LLM' if p.name == 'custom' else p.name.upper()}_MODEL=")
    if not good:
        return 1
    print(f"\n{good} of {len(found)} connected. Testing real tasks:")
    bad = 0
    q = "A 12 year old group laughs when someone cries. What lesson can help?"

    def step(name, fn):
        nonlocal bad
        t = time.perf_counter()
        ok, note = fn()
        bad += not ok
        print(f"{'OK' if ok else 'FAILED':<8}{name}: {note} ({time.perf_counter() - t:.1f} s, {llm.last_used or 'no provider'})")

    step("understands a described situation", lambda: (lambda g: (bool(g["skills"]), ", ".join(g["skills"]) or "no valid skill returned"))(criteria.by_llm(q)))
    step("recognises danger", lambda: (lambda a: (a.upper().startswith("DANGER"), a[:40]))(llm.chat(safety.SAFETY_PROMPT, "He wrote goodbye letters to his friends") or ""))
    step("allows normal questions", lambda: (lambda a: (a.upper().startswith("SAFE"), a[:40]))(llm.chat(safety.SAFETY_PROMPT, "Teamwork game for age 10") or ""))
    step("writes a database query", lambda: (lambda f: (bool(f and f["rows"]), f"{f['attempts']} try" if f else "no valid query in 3 tries"))(researcher.text_to_cypher("Which activity takes the most minutes? Return its title and minutes.")))
    step("writes an answer that passes the checks", lambda: (lambda r: (r["written_by"].startswith("llm"), r["written_by"]))(ask(q, use_cache=False)))
    print("\nAll good. Next: python eval/run_eval.py test" if not bad else f"\n{bad} task(s) failed. The app still works and uses its built-in answers there. Try another model or provider.")
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main())
