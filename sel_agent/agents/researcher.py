"""Researcher agent: answers theory questions from the handbook and fact questions from the graph."""
from functools import lru_cache

import numpy as np

from .. import llm
from ..config import MAX_CYPHER_ATTEMPTS
from ..criteria import STAT, Criteria
from ..embeddings import embed, embed_many
from ..graph_store import knowledge
from ..ontology import COMPETENCIES, STRATEGIES


@lru_cache(maxsize=1)
def library() -> tuple[list[dict], np.ndarray]:
    k = knowledge()
    docs = k.rows("MATCH (p:Passage) RETURN p.id AS id, p.title AS title, p.text AS text ORDER BY p.id")
    docs += [{"id": f"K-{r['id']}", "title": r["name"], "text": f"{r['name']}: {r['definition']}"}
             for r in k.rows("MATCH (c:Competency) RETURN c.id AS id, c.name AS name, c.definition AS definition ORDER BY c.id")]
    return docs, embed_many([f"{d['title']}. {d['text']}" for d in docs])


def search(question: str, crit: Criteria, k: int = 3) -> list[dict]:
    """Vector search, plus a small bonus for passages linked in the graph to a named skill."""
    docs, m = library()
    linked = set()
    if crit.competencies:
        for r in knowledge().rows("MATCH (p:Passage)-[:ABOUT]->(c:Competency) RETURN p.id AS p, c.id AS c"):
            if r["c"] in crit.competencies:
                linked.add(r["p"])
        linked |= {f"K-{c}" for c in crit.competencies}
    s = m @ embed(question) + np.array([0.06 if d["id"] in linked else 0 for d in docs])
    order = np.argsort(-s)[:k]
    return [{**docs[i], "score": round(float(s[i]), 3)} for i in order if s[i] >= s[order[0]] - 0.12]


CYPHER_PROMPT = """You write one read-only Cypher query for this graph. Return only the query, no explanation.
Use only these labels, relationships, properties and directions:
{schema}
Competency ids: {comps}
Strategy ids: {strats}
AgeGroup ids: 6-8, 9-12, 13-18
Example: MATCH (a:Activity)-[:DEVELOPS]->(c:Competency {{id:'empathy'}}) RETURN a.title LIMIT 10"""


def graph_fact(question: str, crit: Criteria) -> dict | None:
    """Counting and listing questions. Uses a safe template; with an LLM, unknown shapes go to text-to-Cypher."""
    if not STAT.search(question):
        return None
    k, q = knowledge(), question.lower()
    if "how many" in q and "activit" in q:
        where, parts = {}, ["MATCH (a:Activity)-[:SUITS]->(g:AgeGroup), (a)-[:USES]->(s:Strategy)"]
        cond = []
        if crit.age_group:
            cond.append("g.id=$g"); where["g"] = crit.age_group
        if crit.strategies:
            cond.append("s.id IN $s"); where["s"] = crit.strategies
        if crit.competencies:
            parts.append("MATCH (a)-[:DEVELOPS]->(c:Competency)")
            cond.append("c.id IN $c"); where["c"] = crit.competencies
        cy = " ".join(parts) + (" WHERE " + " AND ".join(cond) if cond else "") + " RETURN count(DISTINCT a.id) AS activities"
        return {"cypher": cy, "rows": k.rows(cy, **where), "attempts": 1}
    if "strateg" in q or "competenc" in q or "skill" in q:
        rel, lab = ("USES", "Strategy") if "strateg" in q else ("DEVELOPS", "Competency")
        order = "ASC" if re_least(q) else "DESC"
        cy = f"MATCH (a:Activity)-[:{rel}]->(x:{lab}) RETURN x.name AS name, count(*) AS activities ORDER BY activities {order}, name LIMIT 5"
        return {"cypher": cy, "rows": k.rows(cy), "attempts": 1}
    return text_to_cypher(question)


def re_least(q: str) -> bool:
    return "least" in q or "fewest" in q


def text_to_cypher(question: str) -> dict | None:
    """LLM writes a query -> guard checks it -> errors go back to the LLM, at most 3 tries."""
    if not llm.enabled():
        return None
    k = knowledge()
    system = CYPHER_PROMPT.format(schema=k.schema_text(), comps=", ".join(COMPETENCIES), strats=", ".join(STRATEGIES))
    user = question
    for attempt in range(1, MAX_CYPHER_ATTEMPTS + 1):
        out = llm.chat(system, user, 300)
        if out is None:
            return None
        cy = out.replace("```cypher", "").replace("```", "").strip()
        rows, errs = k.safe_query(cy)
        if not errs:
            return {"cypher": cy, "rows": rows, "attempts": attempt}
        user = f"{question}\n\nYour last query:\n{cy}\nProblems:\n- " + "\n- ".join(errs) + "\nWrite a corrected query."
    return None


def research(question: str, crit: Criteria) -> dict:
    return {"passages": search(question, crit), "fact": graph_fact(question, crit)}
