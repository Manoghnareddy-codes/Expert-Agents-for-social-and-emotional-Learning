"""Recommender agent: finds activities and orders them into a programme.

Hybrid retrieval = graph facts (hard rules and links) + vector similarity (meaning).
"""
from functools import lru_cache

import numpy as np

from ..criteria import Criteria, by_llm, by_situation
from ..embeddings import embed, embed_many
from ..graph_store import knowledge


@lru_cache(maxsize=1)
def catalogue() -> tuple[list[dict], np.ndarray]:
    k = knowledge()
    acts = {r["id"]: {**r, "steps": r["steps"].split(" | "), "competencies": {}, "before": []} for r in k.rows(
        "MATCH (s:Strategy)<-[:USES]-(a:Activity)-[:SUITS]->(g:AgeGroup) "
        "RETURN a.id AS id, a.title AS title, a.summary AS summary, a.steps AS steps, a.minutes AS minutes, "
        "a.stage AS stage, g.id AS age_group, s.id AS strategy ORDER BY a.id")}
    for r in k.rows("MATCH (a:Activity)-[d:DEVELOPS]->(c:Competency) RETURN a.id AS a, c.id AS c, d.weight AS w"):
        acts[r["a"]]["competencies"][r["c"]] = r["w"]
    for r in k.rows("MATCH (x:Activity)-[:PREPARES_FOR]->(y:Activity) RETURN x.id AS x, y.id AS y"):
        acts[r["y"]]["before"].append(r["x"])
    items = list(acts.values())
    return items, embed_many([f"{a['title']}. {a['summary']}" for a in items])


@lru_cache(maxsize=1)
def _supports() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for r in knowledge().rows("MATCH (a:Competency)-[:SUPPORTS]->(b:Competency) RETURN a.id AS a, b.id AS b"):
        out.setdefault(r["b"], set()).add(r["a"])
    return out


def vector_only(question: str, k: int) -> list[dict]:
    """Baseline: plain RAG. Similar text only, no graph."""
    items, m = catalogue()
    return [items[i] for i in np.argsort(-(m @ embed(question)))[:k]]


def recommend(question: str, crit: Criteria) -> dict:
    items, m = catalogue()
    sims = m @ embed(question)
    notes = []
    if not crit.competencies or not crit.age_group:
        guess = by_llm(question)           # fills only what the teacher's words left open
        crit.age_group = crit.age_group or guess["age_group"]
        crit.strategies = crit.strategies or guess["styles"]
    if not crit.competencies:
        crit.competencies, crit.inferred = guess["skills"], True
        if not crit.competencies:          # not sure: ask the teacher instead of guessing
            return {"activities": [], "notes": [], "options": by_situation(question)}
        notes.append("You did not name a skill, so I inferred one from your description.")
    if crit.other_ages:
        notes.append(f"You named more than one age group. These are for ages {crit.age_group}; ask again for ages {', '.join(crit.other_ages)}.")
    ok = [i for i, a in enumerate(items) if a["id"] not in crit.exclude and (not crit.age_group or a["age_group"] == crit.age_group)
          and set(a["competencies"]) & set(crit.competencies)]
    if crit.exclude and not ok:
        notes.append("I have already shown everything I have for this skill and age.")
    if crit.max_minutes:
        short = [i for i in ok if items[i]["minutes"] <= crit.max_minutes]
        if short:
            ok = short
        elif ok:
            notes.append(f"Nothing that fits takes {crit.max_minutes} minutes or less, so these are longer.")
    if crit.strategies:
        if not any(items[i]["strategy"] in crit.strategies for i in ok):
            notes.append("No matching activity uses the teaching style you asked for, so I show the closest ones.")
    if not crit.age_group:
        notes.append("You did not give an age, so check the age group of each activity.")

    def score(i):
        a = items[i]
        graph = max(a["competencies"].get(c, 0) for c in crit.competencies)
        return 0.55 * graph + 0.45 * float(sims[i]) + (0.35 if a["strategy"] in crit.strategies else 0)

    ranked = sorted(ok, key=score, reverse=True)
    picked = _path(items, ranked, crit) if crit.program else _diverse(items, m, ranked, score, crit.count)
    if crit.count_asked and 0 < len(picked) < crit.count:
        notes.append(f"I found {len(picked)} that fit, fewer than the {crit.count} you asked for.")
    return {"activities": [{**items[i], "score": round(score(i), 3) if i in ok else None} for i in picked], "notes": notes, "options": []}


def _diverse(items, m, ranked, score, n):
    """Pick good activities that are not near-copies of each other."""
    out: list[int] = []
    pool = ranked[:]
    while pool and len(out) < n:
        best = max(pool, key=lambda i: score(i) - (0.25 * max(float(m[i] @ m[j]) for j in out) if out else 0))
        out.append(best)
        pool.remove(best)
    return out


def _path(items, ranked, crit):
    """Programme: take the best matches, add the warm-ups they depend on, then sort so that
    every activity comes after the ones that prepare for it."""
    idx = {a["id"]: i for i, a in enumerate(items)}
    chosen: list[int] = []
    for i in ranked:
        need = [idx[b] for b in items[i]["before"] if idx[b] not in chosen][:1]
        if i in chosen:
            continue
        if len(chosen) + len(need) + 1 <= crit.count:
            chosen += need + [i]
        elif len(chosen) < crit.count:
            chosen.append(i)
        if len(chosen) >= crit.count:
            break
    # Still short? Add the remaining warm-ups, then widen: skills the target depends on, then skills that build on it.
    for i in list(chosen):
        for b in items[i]["before"]:
            if len(chosen) < crit.count and idx[b] not in chosen:
                chosen.append(idx[b])
    sup = _supports()
    below = set().union(*[sup.get(c, set()) for c in crit.competencies])
    above = {b for b, needs in sup.items() if needs & set(crit.competencies)}
    for ring in (below, above):
        for i, a in enumerate(items):
            if (len(chosen) < crit.count and i not in chosen and a["age_group"] == crit.age_group and ring & set(a["competencies"])
                    and (not crit.max_minutes or a["minutes"] <= crit.max_minutes)):
                chosen.append(i)
    order, left = [], sorted(chosen, key=lambda i: (items[i]["stage"], items[i]["id"]))
    while left:                            # topological sort: prerequisites first
        ids_left = {items[i]["id"] for i in left}
        nxt = next((i for i in left if not set(items[i]["before"]) & ids_left), left[0])
        order.append(nxt)
        left.remove(nxt)
    return order
