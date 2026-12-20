"""The only file that talks to the graph databases. Swap Kuzu for Neo4j here."""
import threading
from functools import lru_cache

import kuzu

from . import guard
from .config import KNOWLEDGE_DB, MAX_ROWS, ROSTER_DB


class GraphStore:
    def __init__(self, path):
        self.db = kuzu.Database(str(path), read_only=True)
        self._local = threading.local()

    @property
    def conn(self):                      # one connection per thread
        if not hasattr(self._local, "c"):
            self._local.c = kuzu.Connection(self.db)
            self._local.c.set_query_timeout(5000)
        return self._local.c

    def rows(self, query: str, limit: int | None = None, **params) -> list[dict]:
        res = self.conn.execute(query, params)
        names, out = res.get_column_names(), []
        while res.has_next() and (limit is None or len(out) < limit):
            out.append(dict(zip(names, res.get_next())))
        return out


class Knowledge(GraphStore):
    @property
    @lru_cache(maxsize=1)
    def schema(self) -> dict:
        nodes, rels = {}, {}
        for t in self.rows("CALL show_tables() RETURN name, type"):
            cols = [c["name"] for c in self.rows(f"CALL table_info('{t['name']}') RETURN name")]
            if t["type"] == "NODE":
                nodes[t["name"]] = cols
            else:
                c = self.rows(f"CALL show_connection('{t['name']}') RETURN *")[0]
                v = list(c.values())
                rels[t["name"]] = {"from": v[0], "to": v[1], "props": cols}
        return {"nodes": dict(sorted(nodes.items())), "rels": dict(sorted(rels.items()))}

    def schema_text(self) -> str:
        s = self.schema
        return "\n".join([f"(:{n} {{{', '.join(p)}}})" for n, p in s["nodes"].items()] +
                         [f"(:{r['from']})-[:{n} {{{', '.join(r['props'])}}}]->(:{r['to']})" for n, r in s["rels"].items()])

    def safe_query(self, query: str) -> tuple[list[dict], list[str]]:
        """For queries written by an LLM: check first, then run with a row limit."""
        errs = guard.check(query, self.schema)
        if errs:
            return [], errs
        try:
            return self.rows(query.strip().rstrip(";"), limit=MAX_ROWS), []
        except Exception as e:
            return [], [str(e)[:300]]


def ensure_built() -> None:
    if not (KNOWLEDGE_DB.exists() and ROSTER_DB.exists()):
        from .build_graph import build
        build()


@lru_cache(maxsize=1)
def knowledge() -> Knowledge:
    ensure_built()
    return Knowledge(KNOWLEDGE_DB)


@lru_cache(maxsize=1)
def roster() -> GraphStore:
    ensure_built()
    return GraphStore(ROSTER_DB)
