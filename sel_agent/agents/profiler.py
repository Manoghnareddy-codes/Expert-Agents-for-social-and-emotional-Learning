"""Profiler agent: reads one class's scores and friendship map. Reports the GROUP only."""
from ..graph_store import knowledge, roster


def class_list() -> list[dict]:
    return knowledge().rows("MATCH (c:Classroom)-[:IN_AGE_GROUP]->(g:AgeGroup) RETURN c.id AS id, c.name AS name, g.id AS age_group ORDER BY c.id")


def profile(class_id: str) -> dict | None:
    k = knowledge()
    info = next((c for c in class_list() if c["id"] == class_id), None)
    if not info:
        return None
    q = ("MATCH (x:Classroom)-[:ASSESSED]->(s:Assessment)-[r:SCORED]->(c:Competency) "
         "RETURN x.id AS class, s.phase AS phase, c.id AS id, c.name AS name, r.score AS score")
    rows = k.rows(q)
    after = {r["id"]: r for r in rows if r["class"] == class_id and r["phase"] == "after"}
    before = {r["id"]: r["score"] for r in rows if r["class"] == class_id and r["phase"] == "before"}
    others: dict[str, list[float]] = {}
    for r in rows:
        if r["class"] != class_id and r["phase"] == "after":
            others.setdefault(r["id"], []).append(r["score"])
    scores = sorted(({"id": i, "name": r["name"], "now": r["score"], "before": before[i],
                      "change": round(r["score"] - before[i], 1),
                      "others": round(sum(others[i]) / len(others[i]), 1)} for i, r in after.items()), key=lambda x: x["now"])
    return {**info, "scores": scores, "weakest": scores[:3], "strongest": scores[::-1][:3], "social": sociogram(class_id)}


def sociogram(class_id: str) -> dict:
    """Cohesion = returned choices / all choices (the sociometric index used by EmoSocio)."""
    r = roster()
    n = r.rows("MATCH (s:Student {class_id:$c}) RETURN count(*) AS n", c=class_id)[0]["n"]
    total = r.rows("MATCH (s:Student {class_id:$c})-[:PREFERS]->(t:Student) RETURN count(*) AS n", c=class_id)[0]["n"]
    mutual = r.rows("MATCH (s:Student {class_id:$c})-[:PREFERS]->(t:Student)-[:PREFERS]->(s) RETURN count(*) AS n", c=class_id)[0]["n"]
    chosen = r.rows("MATCH (s:Student)-[:PREFERS]->(t:Student {class_id:$c}) RETURN count(DISTINCT t.id) AS n", c=class_id)[0]["n"]
    return {"students": n, "cohesion": round(mutual / total, 2) if total else 0.0, "not_chosen": n - chosen}
