"""The agent graph (LangGraph). Read this file first to understand the whole project.

 question -> safety -> hypervisor -> cache -> profiler -> researcher + recommender (parallel) -> writer/verifier
"""
import time
from functools import lru_cache
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from . import criteria as cr
from . import safety
from .agents import profiler, recommender, researcher, writer
from .cache import SemanticCache, cache


class State(TypedDict, total=False):
    question: str
    class_id: str | None
    use_cache: bool
    previous: dict | None
    memory: dict | None
    caution: bool
    search_text: str
    sig: str
    status: str
    plan: list[str]
    criteria: dict
    profile: dict | None
    research: dict | None
    recommendation: dict | None
    answer: str
    evidence: dict
    verified: bool
    written_by: str
    cached: bool
    trace: Annotated[list[dict], lambda a, b: a + b]


def step(name):
    """Records what each agent did and how long it took, so a teacher can see the reasoning."""
    def deco(fn):
        def run(state: State) -> dict:
            t = time.perf_counter()
            out, note = fn(state)
            return {**out, "trace": [{"agent": name, "note": note, "ms": round((time.perf_counter() - t) * 1000, 1)}]}
        return run
    return deco


@step("Safety gate")
def safety_node(s):
    status = safety.check(s["question"])
    if status == "crisis":
        return {"status": status, "answer": safety.CRISIS_REPLY, "plan": [], "verified": True}, "Possible danger to a student. Stopped."
    if status == "private":
        return {"status": status, "answer": safety.PRIVATE_REPLY, "plan": [], "verified": True}, "Asks about a single student. Stopped."
    if safety.other_language(s["question"]):
        return {"status": "language", "answer": safety.LANGUAGE_REPLY, "plan": [], "verified": True}, "Not in English. Stopped."
    if status == "caution":
        return {"status": "ok", "caution": True}, "Borderline. Safety advice is shown above the answer."
    return {"status": "ok", "caution": False}, "No warning signs found."


@step("Hypervisor")
def hypervisor_node(s):
    q, prev = s["question"], s.get("previous")
    c = cr.extract(q)
    merged = cr.follow_up(q, c, prev)
    if merged:
        c, p, text = merged, ["recommender"], f"{prev['question']} ({q})"
    else:
        p, text = cr.plan(q, c, s.get("class_id")), q
    if not p:
        return {"status": "off_topic", "answer": safety.OFF_TOPIC_REPLY, "plan": [], "verified": True}, "Not about SEL."
    if c.age_unsupported and "recommender" in p:
        return {"status": "age", "answer": safety.AGE_REPLY, "plan": [], "criteria": c.dict(), "verified": True}, "Age outside 6 to 18."
    sig = SemanticCache.signature(p, c.dict(), s.get("class_id")) + ("!" if s.get("caution") else "")
    return {"plan": p, "criteria": c.dict(), "search_text": text, "sig": sig}, ("Follow-up. " if merged else "") + "Plan: " + ", ".join(p)


@step("Cache")
def cache_node(s):
    if s.get("use_cache", True):
        hit = cache.get(s["search_text"], s["sig"])
        if hit:
            return {**hit, "cached": True}, "Reused an earlier answer."
    return {"cached": False}, "Nothing reusable."


@step("Profiler")
def profiler_node(s):
    p = profiler.profile(s["class_id"])
    if not p:
        return {"profile": None}, "Unknown class."
    c = dict(s["criteria"])
    if not c["competencies"]:           # the class's needs decide what to recommend
        c["competencies"] = [x["id"] for x in p["weakest"][:2]]
    c["age_group"] = c["age_group"] or p["age_group"]
    return {"profile": p, "criteria": c}, "Weakest: " + ", ".join(x["name"] for x in p["weakest"])


@step("Researcher")
def researcher_node(s):
    r = researcher.research(s["question"], cr.Criteria(**s["criteria"]))
    n = f"Read {len(r['passages'])} passages" + (f"; graph query took {r['fact']['attempts']} try" if r["fact"] else "")
    return {"research": r}, n


@step("Recommender")
def recommender_node(s):
    c = cr.Criteria(**s["criteria"])
    r = recommender.recommend(s["search_text"], c)
    if r["options"]:
        return {"recommendation": r}, "Not sure which skill fits, so I ask the teacher."
    return {"recommendation": r, "criteria": c.dict()}, f"Found {len(r['activities'])} activities for {', '.join(c.competencies) or 'no skill'}"


@step("Writer + verifier")
def writer_node(s):
    out = writer.write(s)
    if "recommender" in s["plan"]:
        shown = (s.get("recommendation") or {}).get("activities") or []
        out["memory"] = {"question": s["search_text"][-300:], "criteria": s["criteria"], "options": (s.get("recommendation") or {}).get("options") or [],
                         "shown": [a["id"] for a in shown], "longest": max((a["minutes"] for a in shown), default=None)}
    if s.get("use_cache", True) and out["verified"]:
        keep = {k: s.get(k) for k in ("profile", "research", "recommendation", "criteria")}
        cache.put(s["search_text"], s["sig"], {**keep, **out})
    return out, f"Written by {out['written_by']}; " + ("all checks passed" if out["verified"] else "CHECK FAILED")


def after_cache(s):
    if s["cached"]:
        return END
    return "profiler" if "profiler" in s["plan"] else workers(s)


def workers(s):
    return [a for a in ("researcher", "recommender") if a in s["plan"]] or "writer"


@lru_cache(maxsize=1)
def app():
    g = StateGraph(State)
    for name, fn in [("safety", safety_node), ("hypervisor", hypervisor_node), ("cache", cache_node), ("profiler", profiler_node),
                     ("researcher", researcher_node), ("recommender", recommender_node), ("writer", writer_node)]:
        g.add_node(name, fn)
    g.add_edge(START, "safety")
    g.add_conditional_edges("safety", lambda s: "hypervisor" if s["status"] == "ok" else END, ["hypervisor", END])
    g.add_conditional_edges("hypervisor", lambda s: "cache" if s["plan"] else END, ["cache", END])
    g.add_conditional_edges("cache", after_cache, ["profiler", "researcher", "recommender", "writer", END])
    g.add_conditional_edges("profiler", workers, ["researcher", "recommender", "writer"])
    g.add_edge("researcher", "writer")
    g.add_edge("recommender", "writer")
    g.add_edge("writer", END)
    return g.compile()


def ask(question: str, class_id: str | None = None, use_cache: bool = True, previous: dict | None = None) -> dict:
    """`previous` is the `memory` from the last answer. It lets a teacher say 'something shorter'."""
    return app().invoke({"question": question, "class_id": class_id, "use_cache": use_cache, "previous": previous, "trace": []})
