"""Web server. Run: uvicorn sel_agent.api:api   then open http://localhost:8000"""
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import llm, safety
from .agents import profiler
from .config import ROOT
from .ontology import COMPETENCIES, STRATEGIES
from .workflow import ask

Skill = Literal[tuple(COMPETENCIES)]
Style = Literal[tuple(STRATEGIES)]
Age = Literal["6-8", "9-12", "13-18"]
Act = Annotated[str, Field(pattern=r"^A\d{2}$")]


@asynccontextmanager
async def lifespan(_):
    ask("empathy activity", use_cache=False)      # load the models once, so the first user does not wait
    yield


api = FastAPI(title="SEL Graph Agent", lifespan=lifespan)
api.mount("/static", StaticFiles(directory=ROOT / "web" / "static"), name="static")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PastCriteria(Strict):
    """What the browser sends back for follow-ups. Checked strictly: a browser can send anything."""
    competencies: list[Skill] = Field([], max_length=15)
    inferred: bool = False
    age_group: Age | None = None
    max_minutes: int | None = Field(None, ge=0, le=999)
    strategies: list[Style] = Field([], max_length=11)
    count: int = Field(3, ge=1, le=8)
    count_asked: bool = False
    program: bool = False
    age_unsupported: bool = False
    other_ages: list[Age] = Field([], max_length=3)
    exclude: list[Act] = Field([], max_length=99)


class Memory(Strict):
    question: str = Field(max_length=300)
    criteria: PastCriteria
    options: list[Skill] = Field([], max_length=15)
    shown: list[Act] = Field([], max_length=20)
    longest: int | None = Field(None, ge=0, le=999)


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    class_id: str | None = Field(None, max_length=20)
    previous: Memory | None = None


@api.get("/", include_in_schema=False)
def page():
    return FileResponse(ROOT / "web" / "index.html", headers={"Content-Security-Policy":
        "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'"})


@api.get("/api/status")
def status():
    return {"llm": llm.enabled(), "providers": [p.name for p in llm.providers()], "llm_problem": llm.last_error, "classes": profiler.class_list(),
            "skills": {k: v[0] for k, v in COMPETENCIES.items()}, "styles": {k: v[0] for k, v in STRATEGIES.items()}}


@api.post("/api/ask")
def ask_endpoint(q: Question):
    if q.class_id and q.class_id not in {c["id"] for c in profiler.class_list()}:
        raise HTTPException(404, "Unknown class")
    r = ask(q.question, q.class_id, previous=q.previous.model_dump() if q.previous else None)
    rec = r.get("recommendation") or {}
    return {"status": r["status"], "answer": r["answer"], "verified": r["verified"], "cached": r.get("cached", False),
            "caution": safety.CAUTION_NOTE if r.get("caution") else "", "by_llm": r.get("written_by", "").startswith("llm"), "writer": r.get("written_by", "").removeprefix("llm: ").split(" (try")[0],
            "options": [{"name": COMPETENCIES[o][0], "about": COMPETENCIES[o][2]} for o in rec.get("options", [])], "notes": rec.get("notes", []),
            "program": bool((r.get("criteria") or {}).get("program")), "activities": rec.get("activities", []), "profile": r.get("profile"),
            "passages": [{k: p[k] for k in ("id", "title", "text")} for p in (r.get("research") or {}).get("passages", [])[:2]],
            "fact": (r.get("research") or {}).get("fact"), "evidence": r.get("evidence", {}), "trace": r["trace"], "memory": r.get("memory")}
