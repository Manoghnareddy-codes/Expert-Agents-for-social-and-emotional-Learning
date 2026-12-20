"""All settings in one place. Put your own values in env.txt (or .env) in the project folder."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    for f in (ROOT / ".env", ROOT / "env.txt"):
        for line in f.read_text(encoding="utf-8-sig").splitlines() if f.exists() else []:
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.split(" #")[0].strip().strip("\"'"))


_load_dotenv()
DATA_DIR = Path(os.getenv("SEL_DATA_DIR", ROOT / "data"))
KNOWLEDGE_DB = DATA_DIR / "knowledge.kuzu"   # the only graph an LLM may query
ROSTER_DB = DATA_DIR / "roster.kuzu"         # student choices; never exposed to an LLM
EMBED_MODEL = os.getenv("SEL_EMBED_MODEL", "BAAI/bge-small-en-v1.5")

# AI provider keys are read by llm.py from the same environment variables.
MAX_CYPHER_ATTEMPTS = 3      # same budget idea as the paper's Researcher agent
MAX_ROWS = 25
CACHE_THRESHOLD = 0.95
SCHOOL_CONTACT = os.getenv("SCHOOL_CONTACT", "your school counsellor or safeguarding lead")
