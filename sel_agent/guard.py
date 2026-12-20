"""Checks a Cypher query (graph database query) BEFORE it runs.

Why: an LLM writes some queries. It may invent labels, try to write data, or read
files from disk. The database is also opened read-only, so this is the second lock.
"""
import re

ALLOWED_START = re.compile(r"^\s*(OPTIONAL\s+)?MATCH\b", re.I)
BANNED = re.compile(
    r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|ALTER|COPY|LOAD|CALL|INSTALL|ATTACH|USE|EXPORT|IMPORT|"
    r"CHECKPOINT|BEGIN|COMMIT|ROLLBACK|COMMENT|PROJECT|EXPLAIN|PROFILE)\b", re.I)
VAR_LENGTH = re.compile(r"\[[^\]]*\*[^\]]*\]")


def _strip_strings(q: str) -> str:
    return re.sub(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"", "''", q)


def check(query: str, schema: dict) -> list[str]:
    """Returns a list of problems. An empty list means the query may run."""
    q = _strip_strings(query).strip().rstrip(";")
    errs = []
    if ";" in q:
        errs.append("Only one statement is allowed.")
    if "//" in q or "/*" in q or "`" in q:
        errs.append("Comments and backticks are not allowed.")
    if not ALLOWED_START.match(q):
        errs.append("Query must start with MATCH.")
    if m := BANNED.search(q):
        errs.append(f"Keyword {m.group(1).upper()} is not allowed.")
    if not re.search(r"\bRETURN\b", q, re.I):
        errs.append("Query must RETURN something.")
    if VAR_LENGTH.search(q):
        errs.append("Variable-length paths are not allowed.")

    nodes, rels = schema["nodes"], schema["rels"]
    var_type: dict[str, str] = {}
    for var, label in re.findall(r"\(\s*(\w*)\s*:\s*(\w+)", q):
        if label not in nodes:
            errs.append(f"Unknown label {label}. Use one of: {', '.join(nodes)}.")
        elif var:
            var_type[var] = label
    for var, rel in re.findall(r"\[\s*(\w*)\s*:\s*(\w+)", q):
        if rel not in rels:
            errs.append(f"Unknown relationship {rel}. Use one of: {', '.join(rels)}.")
        elif var:
            var_type[var] = rel
    for var, prop in re.findall(r"\b([A-Za-z_]\w*)\.([A-Za-z_]\w*)", q):
        t = var_type.get(var)
        props = nodes.get(t) or (rels[t]["props"] if t in rels else None)
        if props is not None and prop not in props:
            errs.append(f"{t} has no property {prop}. It has: {', '.join(props)}.")
    # relationship direction: (a:X)-[:R]->(b:Y)
    for a, r, b in re.findall(r"\(\s*(\w*)[^()]*\)\s*-\s*\[\s*\w*\s*:\s*(\w+)[^\]]*\]\s*->\s*(?=\(\s*(\w*))", q):
        if r in rels:
            for var, want, side in ((a, rels[r]["from"], "start"), (b, rels[r]["to"], "end")):
                if var in var_type and var_type[var] != want:
                    errs.append(f"{r} must {side} at {want}, not {var_type[var]}.")
    return list(dict.fromkeys(errs))
