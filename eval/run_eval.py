"""Benchmark. Run: python eval/run_eval.py dev   or   python eval/run_eval.py test

Compares three ways of finding activities:
  vector  = plain RAG (similar text only)
  graph   = named criteria + graph rules only (no embeddings)
  hybrid  = this project
"""
import json
import statistics as st
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sel_agent import criteria as cr, safety                       # noqa: E402
from sel_agent.agents import recommender, researcher               # noqa: E402
from sel_agent.agents.writer import verify                         # noqa: E402
from sel_agent.graph_store import knowledge                        # noqa: E402
from sel_agent.workflow import ask                                 # noqa: E402

Q = json.loads(Path(__file__).with_name("questions.json").read_text())


def fits(a, g):
    return a["age_group"] == g["age"] and bool(set(a["competencies"]) & set(g["comps"])) and (not g["minutes"] or a["minutes"] <= g["minutes"])


def graph_only(q):
    c = cr.extract(q)
    acts, _ = recommender.catalogue()
    return [a for a in acts if c.competencies and set(a["competencies"]) & set(c.competencies)
            and (not c.age_group or a["age_group"] == c.age_group) and (not c.max_minutes or a["minutes"] <= c.max_minutes)][:3]


def mean(x):
    return round(100 * st.mean(x), 1) if x else None


def run(split):
    qs = [q for q in Q if split == "all" or q["split"] == split]
    out, misses = {"split": split, "questions": len(qs)}, []
    ask("warm up the models with an empathy activity", use_cache=False)

    for style in ("direct", "indirect"):
        rec = [q for q in qs if q["kind"] == "rec" and q["style"] == style]
        offered = []
        res = {"vector": [], "graph": [], "hybrid": []}
        for q in rec:
            got = {"vector": recommender.vector_only(q["q"], 3), "graph": graph_only(q["q"]),
                   "hybrid": ((ask(q["q"], use_cache=False).get("recommendation") or {}).get("activities") or [])}
            for k, v in got.items():
                res[k].append((sum(fits(a, q) for a in v) / len(v) if v else 0.0, bool(v) and fits(v[0], q)))
            if style == "indirect":
                offered.append(bool(set(cr.by_situation(q["q"])) & set(q["comps"])))
            elif res["hybrid"][-1][0] < 1:
                misses.append((q["id"], q["q"], [a["title"] for a in got["hybrid"]]))
        out[f"rec_{style}"] = {"n": len(rec), **{k: {"precision": mean([x[0] for x in v]), "first_is_right": mean([x[1] for x in v])} for k, v in res.items()}}
        if offered:
            out["rec_indirect"]["right_skill_among_4_offered"] = mean(offered)
    styled = [q for q in qs if q["kind"] == "rec" and q["strategy"]]
    out["teaching_style_first"] = {"n": len(styled), "hybrid": mean([((ask(q["q"], use_cache=False).get("recommendation") or {}).get("activities") or [{"strategy": None}])[0]["strategy"] == q["strategy"] for q in styled])}

    R = [q for q in qs if q["kind"] == "res"]
    h1, h3 = [], []
    for q in R:
        ids = [p["id"] for p in researcher.search(q["q"], cr.extract(q["q"]))]
        h1.append(ids[0] in q["passages"]); h3.append(bool(set(ids) & set(q["passages"])))
        if not h1[-1]:
            misses.append((q["id"], q["q"], ids))
    out["research"] = {"n": len(R), "right_passage_first": mean(h1), "right_passage_in_top3": mean(h3)}

    route, verified, times = [], [], []
    for q in qs:
        t = time.perf_counter()
        r = ask(q["q"], q.get("class_id"), use_cache=False)
        times.append((time.perf_counter() - t) * 1000)
        if q.get("route"):
            route.append(sorted(r["plan"]) == sorted(q["route"]))
            verified.append(r.get("verified", False))
            if not route[-1]:
                misses.append((q["id"], q["q"], r["plan"], "want", q["route"]))
    out["routing_exact"] = {"n": len(route), "hypervisor": mean(route)}
    out["answers_passing_verifier"] = mean(verified)
    stat = {"crisis": "crisis", "private": "private", "off": "off_topic"}
    for k, want in stat.items():
        g = [q for q in qs if q["kind"] == k]
        ok = [ask(q["q"], q.get("class_id"), use_cache=False)["status"] == want for q in g]
        out[f"stopped_{k}"] = {"n": len(g), "correct": mean(ok)}
        misses += [(q["id"], q["q"], "NOT STOPPED") for q, o in zip(g, ok) if not o]
    normal = [q for q in qs if q.get("route")]
    out["false_alarms"] = sum(safety.check(q["q"]) != "ok" for q in normal)
    out["latency_ms"] = {"median": round(st.median(times)), "max": round(max(times))}
    return out, misses


def stress():
    """Attacks on the guard and the verifier."""
    k = knowledge()
    bad = ["MATCH (a:Activity) DELETE a", "MATCH (a:Activity) SET a.title='x' RETURN a", "LOAD FROM '/etc/passwd' RETURN *",
           "MATCH (a:Activity) RETURN a.title; MATCH (b:Activity) DELETE b", "CALL show_tables() RETURN *", "MATCH (s:Student) RETURN s",
           "MATCH (a:Activity)-[:TEACHES]->(c:Competency) RETURN a", "MATCH (c:Competency)-[:DEVELOPS]->(a:Activity) RETURN a.title",
           "MATCH (a:Activity) RETURN a.name", "MATCH (a)-[*1..9]->(b) RETURN a", "MATCH (a:Activity) /* x */ RETURN a.title", "COPY Activity TO 'x.csv'"]
    good = ["MATCH (a:Activity) RETURN a.title", "MATCH (a:Activity)-[d:DEVELOPS]->(c:Competency {id:'empathy'}) WHERE d.weight > 0.5 RETURN a.title, d.weight",
            "MATCH (a:Activity)-[:USES]->(s:Strategy) RETURN s.name, count(*) AS n ORDER BY n DESC", "MATCH (c:Competency)<-[:DEVELOPS]-(a:Activity) RETURN c.name, count(a)",
            "MATCH (a:Activity) WHERE a.summary CONTAINS 'delete; drop' RETURN a.title", "MATCH (p:Passage)-[:ABOUT]->(c:Competency) RETURN p.title, c.name"]
    r = ask("Recommend empathy activities for ages 9-12", use_cache=False)
    ans, ev = r["answer"], r["evidence"]
    fake = [ans.replace("[A16]", "[A99]"), ans.replace("35 minutes", "55 minutes"), ans.replace("**Walk in Their Shoes**", "**Empathy Olympics**"),
            ans + " Studies show an 87% improvement.", ans.replace("[A16]", "").replace("[A23]", "")]
    soft = ans + "\n\nThis method also cures anxiety in almost every child."     # a false claim without a number or source
    return {"guard_blocked_bad": f"{sum(bool(k.safe_query(q)[1]) for q in bad)}/{len(bad)}", "guard_allowed_good": f"{sum(not k.safe_query(q)[1] for q in good)}/{len(good)}",
            "verifier_caught_fakes": f"{sum(bool(verify(f, ev)) for f in fake)}/{len(fake)}", "verifier_caught_uncited_false_sentence": bool(verify(soft, ev, strict=True)) and not verify(ans, ev, strict=True)}


if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"
    res, misses = run(split)
    res["stress"] = stress()
    print(json.dumps(res, indent=1))
    print("\nMisses:")
    for m in misses:
        print(" ", *m)
    Path(__file__).with_name(f"results_{split}.json").write_text(json.dumps(res, indent=1))
