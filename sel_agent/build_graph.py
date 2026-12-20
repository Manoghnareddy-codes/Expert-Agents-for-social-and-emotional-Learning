"""Creates both graph databases from the seed data. Run: python -m sel_agent.build_graph"""
import random
import shutil

import kuzu

from .config import DATA_DIR, KNOWLEDGE_DB, ROSTER_DB
from .ontology import AGE_GROUPS, COMPETENCIES, STRATEGIES, SUPPORTS
from .seed_activities import A, PREPARES_FOR
from .seed_handbook import H

KNOWLEDGE_SCHEMA = [
    "CREATE NODE TABLE Competency(id STRING PRIMARY KEY, name STRING, level STRING, definition STRING)",
    "CREATE NODE TABLE Strategy(id STRING PRIMARY KEY, name STRING, definition STRING)",
    "CREATE NODE TABLE AgeGroup(id STRING PRIMARY KEY, min_age INT64, max_age INT64)",
    "CREATE NODE TABLE Activity(id STRING PRIMARY KEY, title STRING, summary STRING, steps STRING, minutes INT64, stage INT64)",
    "CREATE NODE TABLE Passage(id STRING PRIMARY KEY, title STRING, text STRING)",
    "CREATE NODE TABLE Classroom(id STRING PRIMARY KEY, name STRING)",
    "CREATE NODE TABLE Assessment(id STRING PRIMARY KEY, phase STRING, day INT64)",
    "CREATE REL TABLE DEVELOPS(FROM Activity TO Competency, weight DOUBLE)",
    "CREATE REL TABLE USES(FROM Activity TO Strategy)",
    "CREATE REL TABLE SUITS(FROM Activity TO AgeGroup)",
    "CREATE REL TABLE PREPARES_FOR(FROM Activity TO Activity)",
    "CREATE REL TABLE SUPPORTS(FROM Competency TO Competency)",
    "CREATE REL TABLE ABOUT(FROM Passage TO Competency)",
    "CREATE REL TABLE IN_AGE_GROUP(FROM Classroom TO AgeGroup)",
    "CREATE REL TABLE ASSESSED(FROM Classroom TO Assessment)",
    "CREATE REL TABLE SCORED(FROM Assessment TO Competency, score DOUBLE)",
    "CREATE REL TABLE APPLIED(FROM Classroom TO Activity, day INT64)",
]
ROSTER_SCHEMA = [
    "CREATE NODE TABLE Student(id STRING PRIMARY KEY, class_id STRING)",
    "CREATE REL TABLE PREFERS(FROM Student TO Student)",
    "CREATE REL TABLE REJECTS(FROM Student TO Student)",
]
# Invented demo classes: id, name, age group, weak competencies, number of students
CLASSES = [
    ("C1", "Demo class 3A", "6-8", ["emotional-regulation", "teamwork"], 18),
    ("C2", "Demo class 6B", "9-12", ["group-emotional-climate", "empathy"], 20),
    ("C3", "Demo class 9C", "13-18", ["self-esteem", "assertiveness"], 20),
    ("C4", "Demo class 7A", "9-12", ["self-motivation", "flexibility"], 16),
]


def _fresh(path):
    for p in path.parent.glob(path.name + "*"):
        shutil.rmtree(p) if p.is_dir() else p.unlink()


def build(seed: int = 7) -> None:
    rng = random.Random(seed)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _fresh(KNOWLEDGE_DB), _fresh(ROSTER_DB)

    db = kuzu.Database(str(KNOWLEDGE_DB))
    c = kuzu.Connection(db)
    for q in KNOWLEDGE_SCHEMA:
        c.execute(q)
    run = c.execute

    def link(a, aid, rel, b, bid, props="", **kw):
        run(f"MATCH (a:{a} {{id:$a}}), (b:{b} {{id:$b}}) CREATE (a)-[:{rel} {props}]->(b)", {"a": aid, "b": bid, **kw})

    for k, (n, lvl, d, _) in COMPETENCIES.items():
        run("CREATE (:Competency {id:$i,name:$n,level:$l,definition:$d})", {"i": k, "n": n, "l": lvl, "d": d})
    for k, (n, d, _) in STRATEGIES.items():
        run("CREATE (:Strategy {id:$i,name:$n,definition:$d})", {"i": k, "n": n, "d": d})
    for k, (lo, hi) in AGE_GROUPS.items():
        run("CREATE (:AgeGroup {id:$i,min_age:$a,max_age:$b})", {"i": k, "a": lo, "b": hi})
    for a, b in SUPPORTS:
        link("Competency", a, "SUPPORTS", "Competency", b)
    for i, t, age, mins, stage, comps, strat, summ, steps in A:
        run("CREATE (:Activity {id:$i,title:$t,summary:$s,steps:$st,minutes:$m,stage:$g})",
            {"i": i, "t": t, "s": summ, "st": " | ".join(steps), "m": mins, "g": stage})
        link("Activity", i, "SUITS", "AgeGroup", age)
        link("Activity", i, "USES", "Strategy", strat)
        for k, w in comps.items():
            link("Activity", i, "DEVELOPS", "Competency", k, "{weight:$w}", w=float(w))
    for a, b in PREPARES_FOR:
        link("Activity", a, "PREPARES_FOR", "Activity", b)
    for i, t, txt, comps in H:
        run("CREATE (:Passage {id:$i,title:$t,text:$x})", {"i": i, "t": t, "x": txt})
        for k in comps:
            link("Passage", i, "ABOUT", "Competency", k)

    rdb = kuzu.Database(str(ROSTER_DB))
    r = kuzu.Connection(rdb)
    for q in ROSTER_SCHEMA:
        r.execute(q)
    for cid, name, age, weak, n in CLASSES:
        run("CREATE (:Classroom {id:$i,name:$n})", {"i": cid, "n": name})
        link("Classroom", cid, "IN_AGE_GROUP", "AgeGroup", age)
        applied = rng.sample([a for a in A if a[2] == age and set(a[5]) & set(weak)], 2)
        for j, a in enumerate(applied):
            link("Classroom", cid, "APPLIED", "Activity", a[0], "{day:$d}", d=14 * (j + 1))
        base = {k: rng.uniform(40, 50) if k in weak else rng.uniform(58, 76) for k in COMPETENCIES}
        touched = {k for a in applied for k in a[5]}
        for phase, day in (("before", 0), ("after", 56)):
            sid = f"{cid}-{phase}"
            run("CREATE (:Assessment {id:$i,phase:$p,day:$d})", {"i": sid, "p": phase, "d": day})
            link("Classroom", cid, "ASSESSED", "Assessment", sid)
            for k, v in base.items():
                s = v if phase == "before" else v + rng.uniform(-2, 2) + (rng.uniform(2, 6) if k in touched else 0)
                link("Assessment", sid, "SCORED", "Competency", k, "{score:$s}", s=round(s, 1))
        ids = [f"{cid}-S{j + 1:02d}" for j in range(n)]
        for s in ids:
            r.execute("CREATE (:Student {id:$i,class_id:$c})", {"i": s, "c": cid})
        loner = set(rng.sample(ids, 2 if "group-emotional-climate" in weak else 1))
        prefs = {s: set(rng.sample([t for t in ids if t != s and t not in loner], 3)) for s in ids}
        for s in ids:                       # some choices are returned, as in real classes
            for t in sorted(prefs[s]):      # sorted: sets have no fixed order, and the data must be repeatable
                if s not in loner and rng.random() < 0.35:
                    prefs[t].add(s)
        for s in ids:
            for t in sorted(prefs[s]):
                r.execute("MATCH (a:Student {id:$a}),(b:Student {id:$b}) CREATE (a)-[:PREFERS]->(b)", {"a": s, "b": t})
            if rng.random() < 0.4:
                t = rng.choice([t for t in ids if t != s and t not in prefs[s]])
                r.execute("MATCH (a:Student {id:$a}),(b:Student {id:$b}) CREATE (a)-[:REJECTS]->(b)", {"a": s, "b": t})
    for x in (c, db, r, rdb):
        x.close()


if __name__ == "__main__":
    build()
    print(f"Built {KNOWLEDGE_DB} and {ROSTER_DB}")
