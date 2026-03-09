"""
Jina AI embeddings wrapper (jina-embeddings-v3, 1024 dimensions).
Uses Jina AI HTTP API — no local model, no PyTorch required.
"""

from __future__ import annotations

import os
import httpx
import structlog

logger = structlog.get_logger(__name__)

JINA_API_URL = "https://api.jina.ai/v1/embeddings"
JINA_MODEL = "jina-embeddings-v3"
EMBEDDING_DIM = 1024


def _get_api_key() -> str:
    key = os.environ.get("JINA_API_KEY", "")
    if not key:
        raise ValueError("JINA_API_KEY environment variable not set")
    return key


def embed(text: str | list[str], normalize: bool = True) -> list:
    """
    Generate embeddings via Jina AI API.

    Args:
        text: Single string or list of strings
        normalize: Whether to L2-normalize (True for cosine similarity)

    Returns:
        For single text: list[float] of 1024 dimensions
        For multiple texts: list[list[float]]
    """
    single = isinstance(text, str)
    texts = [text] if single else text

    response = httpx.post(
        JINA_API_URL,
        headers={
            "Authorization": f"Bearer {_get_api_key()}",
            "Content-Type": "application/json",
        },
        json={
            "model": JINA_MODEL,
            "input": texts,
            "normalized": normalize,
        },
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()["data"]
    embeddings = [item["embedding"] for item in sorted(data, key=lambda x: x["index"])]

    return embeddings[0] if single else embeddings


def embed_query(query: str) -> list[float]:
    """Embed a search query for knowledge base lookup."""
    return embed(query, normalize=True)


def get_dimensions() -> int:
    """Return the embedding dimension (1024 for jina-embeddings-v3)."""
    return EMBEDDING_DIM


def get_model():
    """No-op — kept for compatibility with startup code that calls get_model()."""
    logger.info("embedding_backend", model=JINA_MODEL, dimensions=EMBEDDING_DIM, hosted="jina_ai_api")
    return True
