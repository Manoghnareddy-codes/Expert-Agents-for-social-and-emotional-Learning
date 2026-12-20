"""Outside test: the paper authors' own 15 teacher questions with their own labels.

Not shipped here (their repository is CC BY-NC 4.0). To run it:
  git clone https://gitlab.com/netmode/myselagent.git ../myselagent
  python eval/external_check.py ../myselagent
Scores criteria extraction with the authors' F2 formula. Their published files give 0.777 (Claude) and 0.722 (GPT).
"""
import re
import statistics as st
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sel_agent import criteria as cr   # noqa: E402

STYLE = {"arts-based": "arts-based-learning", "role-play": "role-playing", "collaborative": "collaborative-learning", "peer-learning": "peer-to-peer-learning",
         "project-based": "project-based-learning", "case-study": "case-study-learning", "problem-based": "problem-based-learning",
         "cross-curricular": "cross-curricular-learning", "experiential": "experiental-learning", "out-of-school": "ost"}


def parse(cell):
    return {k.strip().lower().lstrip("- "): {x.strip().lower() for x in v.split(",") if x.strip()}
            for k, v in (l.split(":", 1) for l in re.split(r"\r?\n", str(cell)) if ":" in l)}


def f2(pred, ref):
    tp = len(pred & ref)
    if not tp:
        return 0.0
    p, r = tp / len(pred), tp / len(ref)
    return 5 * p * r / (4 * p + r)


d = pd.read_csv(Path(sys.argv[1]) / "files/evaluation_datasets/activities_recomender_questions.csv")
S = {"competences": [], "didactic strategies": [], "age group": []}
check = {"gpt": [], "claude": []}
offered = []
for _, row in d.iterrows():
    ref, c = parse(row["reference"]), cr.extract(row["question"])
    g = cr.by_llm(row["question"])
    pred = {"competences": set(c.competencies or g["skills"] or cr.by_situation(row["question"], 2)),
            "didactic strategies": {STYLE.get(x, x) for x in c.strategies or g["styles"]}, "age group": {c.age_group or g["age_group"]} - {None}}
    for k in S:
        S[k].append(f2(pred[k], ref.get(k, set())))
    for who, col in (("gpt", "response_gpt4o"), ("claude", "response_claude")):
        check[who].append(st.mean(f2(parse(row[col]).get(k, set()), ref.get(k, set())) for k in S))
    offered.append(bool(set(c.competencies or cr.by_situation(row["question"])) & ref.get("competences", set())))
print("ours:", {k: round(st.mean(v), 3) for k, v in S.items()}, "overall", round(st.mean(st.mean(v) for v in S.values()), 3))
print("authors' LLMs, recomputed here:", {k: round(st.mean(v), 3) for k, v in check.items()})
print("a correct skill found or offered:", f"{sum(offered)}/{len(offered)}")
