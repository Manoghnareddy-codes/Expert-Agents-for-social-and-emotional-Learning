"""Semantic cache: reuse an answer when nearly the same question was asked.

Similar wording is not enough. 'Empathy for ages 6-8' and 'Empathy for ages 9-12' look almost
equal to an embedding model, so the search criteria, plan and class must also match exactly.
"""
import json
from collections import OrderedDict
from threading import Lock

from .config import CACHE_THRESHOLD
from .embeddings import embed


class SemanticCache:
    def __init__(self, size: int = 500):
        self.size, self.items, self.lock = size, OrderedDict(), Lock()

    @staticmethod
    def signature(plan, criteria, class_id) -> str:
        return json.dumps([plan, criteria, class_id], sort_keys=True)

    def get(self, question: str, sig: str) -> dict | None:
        v = embed(question)
        with self.lock:
            best = max(self.items.get(sig, []), key=lambda e: float(e[0] @ v), default=None)
        return best[1] if best and float(best[0] @ v) >= CACHE_THRESHOLD else None

    def put(self, question: str, sig: str, value: dict) -> None:
        with self.lock:
            self.items.setdefault(sig, []).append((embed(question), value))
            self.items.move_to_end(sig)
            while len(self.items) > self.size:
                self.items.popitem(last=False)


cache = SemanticCache()
