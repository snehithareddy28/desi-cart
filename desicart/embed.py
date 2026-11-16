"""Multilingual sentence embeddings for matching a list line to a product title.

The model (intfloat/multilingual-e5-small, ~470 MB) is downloaded on first use and
kept in memory. e5 wants "query: " / "passage: " prefixes. Vectors are cached per
text, so re-scoring the same pool across ablations is cheap.
"""

from __future__ import annotations

from functools import lru_cache

MODEL_NAME = "intfloat/multilingual-e5-small"


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer  # optional dependency: pip install -e ".[embed]"

    return SentenceTransformer(MODEL_NAME)


@lru_cache(maxsize=20000)
def _vec(text: str):
    return _model().encode(text, normalize_embeddings=True)


def similarities(query: str, titles: list[str]) -> list[float]:
    """Cosine similarity of one list line against each product title."""
    q = _vec(f"query: {query}")
    return [float(q @ _vec(f"passage: {t}")) for t in titles]
