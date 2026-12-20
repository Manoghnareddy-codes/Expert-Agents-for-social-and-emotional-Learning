import os

import pytest

from sel_agent import config, llm   # noqa: F401  (config loads env.txt first)


@pytest.fixture(autouse=True)
def no_real_keys(monkeypatch):
    """Tests must never spend your credit: hide real keys from them."""
    for k in [k for k in os.environ if k.endswith(("_API_KEY", "_MODEL")) or k.startswith("LLM_")]:
        monkeypatch.delenv(k)
    llm.reset()
