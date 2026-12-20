"""Repairs messy typing before we look for skills and ages: typos, number words, fancy dashes."""
import difflib
import re
from functools import lru_cache

from .ontology import COMPETENCIES, STRATEGIES

NUM = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen".split())}
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11, "xii": 12}
CORE = """activity activities exercise programme program session sessions students student teenagers teenager children classroom recommend suggest lesson minutes
suicidal suicide depressed harming abused management friendship friendships friends assertiveness""".split()


@lru_cache(maxsize=1)
def vocabulary() -> list[str]:
    words = {w for t in (COMPETENCIES, STRATEGIES) for v in t.values() for cue in (*v[-1], v[0]) for w in re.findall(r"[a-z]+", cue.lower()) if len(w) >= 6}
    return sorted(words | set(CORE))


@lru_cache(maxsize=1)
def normal_words() -> set[str]:
    """Correct words that look like a skill word and must not be 'repaired'."""
    return set("""motivate motivates express expressing expresses expressed feeling sharing caring scaring hopeful emotion friend friendly student's lessons
    activities exercises projects conflict actively active activate stranger strangers strange anger angrily danger leading reading trusting thrust minute management
    collaboration cooperating cooperates confidently assertively influences influenced relation relations related station adapted adapting optimists children's programs programmes
    regulate regulated regulation personal persons shared persona strong sessions pressing impression depression expressive teenage recommended suggested suggestion suggestions""".split())


def clean(text: str) -> str:
    t = text.lower()
    t = re.sub(r"[\u2010-\u2015\u2212]", "-", t)
    t = re.sub(r"[\u2018\u2019]", "'", t)
    t = re.sub(r"[\u200b-\u200f\u202a-\u202e]", "", t)
    t = re.sub(r"\b(class|grade|standard|std|year)\s+([ivx]+)\b", lambda m: f"{m[1]} {ROMAN[m[2]]}" if m[2] in ROMAN else m[0], t)
    for pat, mins in ((r"(a )?quarter of an hour", 15), (r"half an hour|half hour", 30), (r"(an|one) hour", 60)):
        t = re.sub(rf"\b(?:{pat})\b", f"{mins} minutes", t)
    t = re.sub(r"\b(" + "|".join(NUM) + r")\b(?=[\s-]*(year|yr|min|session|activit|lesson|week|step|\b(?:and|to|or)\b\s+\w+\s+year))", lambda m: NUM[m[1]], t)
    t = re.sub(r"\b(aged?|ages|around|about|of)\s+(" + "|".join(NUM) + r")\b", lambda m: f"{m[1]} {NUM[m[2]]}", t)
    t = re.sub(r"\bmgmt\b", "management", t)
    vocab, fine = set(vocabulary()), normal_words()

    def fix(m):
        w = m[0]
        if w in vocab or w in fine:
            return w
        near = difflib.get_close_matches(w, vocabulary(), n=1, cutoff=0.84)
        return near[0] if near and near[0][0] == w[0] else w
    return re.sub(r"[a-z]{5,}", fix, t[:3000])
