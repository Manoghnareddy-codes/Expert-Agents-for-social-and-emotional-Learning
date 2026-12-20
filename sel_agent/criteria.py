"""Turns a teacher's sentence into clear search criteria and a plan (which agents to use)."""
import json
import re
from dataclasses import asdict, dataclass, field

from . import llm
from .embeddings import embed, embed_many
from .textfix import clean
from .ontology import AGE_GROUPS, COMPETENCIES, STRATEGIES


@dataclass
class Criteria:
    competencies: list[str] = field(default_factory=list)
    inferred: bool = False              # True when guessed from meaning, not from a named skill
    age_group: str | None = None
    max_minutes: int | None = None
    strategies: list[str] = field(default_factory=list)
    count: int = 3
    count_asked: bool = False           # did the teacher type a number?
    program: bool = False
    age_unsupported: bool = False       # the teacher gave an age outside 6 to 18
    other_ages: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)   # activities already shown

    def dict(self):
        return asdict(self)


# Everyday situations that point to a skill. Used when the teacher names no skill.
SITUATIONS = {
    "self-awareness": ["students cannot say what they feel or why", "they do not notice their own mood"],
    "emotional-regulation": ["children scream, hit or throw things when upset", "strong worry takes over under pressure", "they explode over small things"],
    "self-motivation": ["students quit when work gets hard", "they do not try and stop after the first mistake"],
    "optimism": ["students always expect to fail", "they say nothing will ever get better"],
    "self-esteem": ["students feel ugly, stupid or not good enough", "they compare themselves with others and feel worse"],
    "empathy": ["students are unkind about a classmate's pain", "they do not care how classmates feel"],
    "teamwork": ["the group cannot divide work or materials fairly", "one student does all the work in the group"],
    "flexibility": ["students get upset when the timetable or plan changes", "they insist on doing things only one way"],
    "emotional-expression": ["a child keeps problems inside", "students hide their feelings"],
    "assertiveness": ["students follow the crowd against their own wishes", "they cannot refuse a dare or speak for themselves"],
    "influence": ["students want to start something good and get others to join", "older students should set an example"],
    "relationships": ["two friends stopped talking after a rumour", "a student has no friends and sits alone"],
    "group-emotional-awareness": ["the class does not notice when the mood in the room turns bad"],
    "group-emotional-regulation": ["the class keeps arguing and cannot settle fights", "a quarrel spreads to the entire class"],
    "group-emotional-climate": ["some students are always picked last or teased", "students do not feel safe or welcome in the class"],
}
_SIT = [(k, s) for k, v in SITUATIONS.items() for s in v]
_sit_matrix = None

INFER_PROMPT = """A teacher describes a classroom need. Turn it into search criteria.
Skills:
{skills}
Teaching styles: {styles}
Age groups: 6-8, 9-12, 13-18
Reply with JSON only: {{"skills": [1 or 2 ids], "styles": [ids, only if the teacher hints at one], "age_group": "9-12" or null}}"""


def by_llm(text: str) -> dict:
    """Asks the LLM for search criteria. Anything outside our fixed lists is dropped."""
    empty = {"skills": [], "styles": [], "age_group": None}
    if not llm.enabled():
        return empty
    out = llm.chat(INFER_PROMPT.format(skills="\n".join(f"{k}: {v[2]}" for k, v in COMPETENCIES.items()), styles=", ".join(STRATEGIES)), text)
    m = re.search(r"\{.*\}", out or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return empty

    def pick(key, allowed, n):
        v = d.get(key)
        return [x for x in v if isinstance(x, str) and x in allowed][:n] if isinstance(v, list) else []
    age = d.get("age_group")
    return {"skills": pick("skills", COMPETENCIES, 2), "styles": pick("styles", STRATEGIES, 2),
            "age_group": age if isinstance(age, str) and age in AGE_GROUPS else None}


def _norm(t: str) -> str:
    return " " + re.sub(r"\s+", " ", re.sub(r"[-_/]", " ", t.lower())) + " "


def _has(text: str, cue: str) -> bool:
    return re.search(r"\b" + re.escape(cue), text) is not None if len(cue) > 4 else re.search(r"\b" + re.escape(cue) + r"\b", text) is not None


def by_situation(text: str, top: int = 4) -> list[str]:
    global _sit_matrix
    if _sit_matrix is None:
        _sit_matrix = embed_many([s for _, s in _SIT])
    sims = _sit_matrix @ embed(text)
    best: dict[str, float] = {}
    for (k, _), s in zip(_SIT, sims):
        best[k] = max(best.get(k, 0), float(s))
    order = sorted(best, key=best.get, reverse=True)
    return order[:top]


def find_ages(text: str) -> tuple[list[str], bool]:
    """Returns the age groups mentioned, in order, and whether an age outside 6 to 18 was given."""
    t = re.sub(r"\s+", " ", clean(text).replace("-", " "))
    t = re.sub(r"\d+ ?(min|session|activit|lesson|week|step)\w*", " ", t)
    found: list[str] = []
    for m in re.finditer(r"\b(\d{1,2}) (?:to |and |& )?(\d{1,2})\b", t):
        if f"{m[1]}-{m[2]}" in AGE_GROUPS:
            found.append(f"{m[1]}-{m[2]}")
    ages = [int(x) for x in re.findall(r"\b(?:aged?|ages|are|around|about|(?:kids|children|students|pupils) of)\s*:?\s*(\d{1,3})\b", t)]
    ages += [int(x) for x in re.findall(r"\b(\d{1,3})\s*(?:years?|yrs?|yo\b|y o\b)", t)]
    ages += [int(x) + 5 for x in re.findall(r"\b(?:grade|class|standard|std|year)\s+(\d{1,2})\b", t) + re.findall(r"\b(\d{1,2})(?:st|nd|rd|th)\s+(?:grade|class|standard)", t)]
    words = "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split()
    ages += [words.index(x) + 6 for x in re.findall(r"\b(" + "|".join(words) + r") (?:grade|standard|year)", t)]
    if not found:
        for a in ages:
            found += [k for k, (lo, hi) in AGE_GROUPS.items() if lo <= a <= hi]
        for k, pat in (("13-18", r"teen\w*|adolescen\w*|high school\w*|secondary"), ("9-12", r"upper primary|middle school\w*|preteens?"), ("6-8", r"lower primary|little ones|early primary|first graders?")):
            if re.search(rf"\b({pat})\b", t):
                found.append(k)
    return list(dict.fromkeys(found)), bool(ages) and not found


def find_age(text: str) -> str | None:
    ages, _ = find_ages(text)
    return ages[0] if ages else None


def extract(text: str) -> Criteria:
    t = _norm(clean(text))
    ages, outside = find_ages(text)
    c = Criteria(age_group=ages[0] if ages else None, age_unsupported=outside, other_ages=ages[1:])
    c.competencies = [k for k, v in COMPETENCIES.items() if any(_has(t, cue) for cue in v[3])]
    # "group emotional regulation" also contains "emotional regulation": keep the specific one
    for g, single in (("group-emotional-regulation", "emotional-regulation"),):
        if "group emotional regulation" in t and single in c.competencies and t.count("emotional regulation") == 1:
            c.competencies.remove(single)
    # "they lose a game" describes a problem; it is not a request for a game
    t = re.sub(r"\b(los\w+|lost|win\w*|won|play\w*|during|after) (a |the |at |their )*(video )?games?\b", " ", t)
    c.strategies = [k for k, v in STRATEGIES.items() if any(_has(t, cue) for cue in v[2])]
    if m := re.search(r"\b(\d{1,3})\s*(?:min\b|mins\b|minutes?\b)", t):
        c.max_minutes = int(m.group(1))
    if m := re.search(r"\b(\d{1,2})\s+(?:session|activit|lesson|week|step)\w*", t):
        c.count, c.count_asked = max(1, min(int(m.group(1)), 8)), True
    c.program = bool(re.search(r"\b(program(me)?|learning path|pathway|sequence|series|curriculum|\d+ (session|week)s?)\b", t))
    if c.program and not re.search(r"\b\d{1,2}\s+(?:session|activit|lesson|week|step)", t):
        c.count = 4
    return c


REC = re.compile(r"\b(recommend|suggest|activit\w*|exercises?|games?|ideas?|lesson|session|program(me)?|plan|path|project|drawing|role[- ]?play\w*|something on|what can (i|we) (do|run)|what (should|can) we do|what can help)\b", re.I)
RES = re.compile(r"\b(what is|what are|what does|what's|explain|define|meaning|difference between|how (do|should|can) (i|we|teachers?) |how to|why|when should|in what order|what should (i|a teacher)|how many|which (strateg|compet|activit)\w*.*\b(most|least)|evidence|research)\b", re.I)
PROF = re.compile(r"\b(my|this|our|the) (class|classroom)('s)?\b.*\b(doing|results?|profile|weak\w*|strong\w*|strength|needs?|improv\w*|scores?|assessment|emotionally)\b|\b(results?|profile|needs?|weak\w*|scores?|areas|based on)\b.*\b(my|this|our|the) (class|classroom)\b", re.I)
SEL_HINT = re.compile(r"\b(sel|social|emotion\w*|feeling\w*|student|students|pupils?|class|classroom|classmates?|kids?|children|teen\w*|teacher\w*|sociograms?|cohesion|programmes?|sessions?|activit\w*|behaviou?r|counsel\w*|competenc\w*|school|handbook|privacy|debrief|famil\w*|role[- ]?play\w*)\b", re.I)
STAT = re.compile(r"\bhow many\b|\bwhich\b.*\b(most|least|fewest)\b|\blist (all|every)\b", re.I)


FOLLOW = re.compile(r"\b(another|different|others?|more|else|shorter|quicker|longer|instead|same|those|these|them|it|that|what about|how about|now|also|less than|under|only|make|again)\b", re.I)


def follow_up(text: str, c: Criteria, prev: dict | None) -> Criteria | None:
    """Short messages such as 'something shorter' only make sense with the last request.
    Returns the last criteria with the new wishes laid on top, or None if this is a fresh question."""
    if not prev or len(text.split()) > 12:
        return None
    waiting = bool(prev.get("options")) and bool(c.competencies)
    if not waiting and (not FOLLOW.search(text) or (c.competencies and c.age_group) or re.search(r"\b(explain|define|what is|what are|why)\b", text, re.I)):
        return None
    old = Criteria(**prev["criteria"])
    t = text.lower()
    new = Criteria(competencies=c.competencies or old.competencies, age_group=c.age_group or old.age_group, age_unsupported=c.age_unsupported,
                   max_minutes=c.max_minutes or old.max_minutes, strategies=c.strategies or old.strategies,
                   count=c.count if c.count_asked or c.program else old.count, count_asked=c.count_asked or old.count_asked, program=c.program or old.program)
    if re.search(r"\b(shorter|quicker|faster)\b", t) and prev.get("longest"):
        new.max_minutes = max(5, prev["longest"] - 1)
    if re.search(r"\b(another|different|others?|more|else)\b", t):
        new.exclude = list(dict.fromkeys([*old.exclude, *prev.get("shown", [])]))
    return new


def plan(text: str, crit: Criteria, class_id: str | None) -> list[str]:
    """Chooses the agents. Unlike the paper's supervisor, it may choose several at once."""
    text = clean(text)
    if not (SEL_HINT.search(text) or crit.competencies or crit.age_group):
        return []
    agents = []
    stat = bool(STAT.search(text))
    prof = bool(PROF.search(text)) and class_id is not None
    if prof:
        agents.append("profiler")
    how_to = RES.search(text)
    wants_rec = bool(REC.search(text)) and not stat
    definition = re.search(r"\b(what is|what's|explain|define|difference between|meaning)\b", text, re.I)
    if how_to and (definition or stat or not wants_rec or not (crit.age_group or crit.competencies or prof)) and not prof:
        agents.append("researcher")
        if wants_rec and not (re.search(r"\b(suggest|recommend|which (exercises?|activit\w*)|give me)\b", text, re.I)):
            wants_rec = False
    if wants_rec or not agents:
        agents.append("recommender")
    return agents
