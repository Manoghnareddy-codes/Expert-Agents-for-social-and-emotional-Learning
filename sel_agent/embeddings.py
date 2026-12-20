"""Turns text into lists of numbers (embeddings) so similar meanings sit close together."""
from functools import lru_cache

import numpy as np

from .config import EMBED_MODEL


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding
    return TextEmbedding(EMBED_MODEL)


@lru_cache(maxsize=4096)
def embed(text: str) -> np.ndarray:
    v = np.asarray(next(iter(_model().embed([text]))), dtype=np.float32)
    return v / np.linalg.norm(v)


def embed_many(texts: list[str]) -> np.ndarray:
    m = np.asarray(list(_model().embed(texts)), dtype=np.float32)
    return m / np.linalg.norm(m, axis=1, keepdims=True)
