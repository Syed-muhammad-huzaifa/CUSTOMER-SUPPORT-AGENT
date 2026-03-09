"""
knowledge.py — Step 2 of the loop.

Simple keyword-based search over product-docs.md.
Prototype: no vector DB needed — just TF-style scoring.
Swap with pgvector in production.
"""

import os
import re
from pathlib import Path
from typing import List
from dataclasses import dataclass


# ── locate product-docs.md relative to this file ─────────────────────────────
_REPO_ROOT = Path(__file__).resolve().parents[2]
_DOCS_PATH = _REPO_ROOT / "context" / "product-docs.md"

MAX_SEARCHES_PER_TICKET = 2   # hard limit from discovery-log


@dataclass
class SearchResult:
    section_title: str
    content: str
    score: float              # higher = more relevant


def _load_sections(path: Path) -> List[dict]:
    """
    Parse product-docs.md into sections.
    Splits at both ## and ### headings for granular search.
    Filters out internal agent instruction sections.
    """
    text = path.read_text(encoding="utf-8")
    # Split at any markdown heading level 2 or 3
    raw_sections = re.split(r'\n(?=#{2,3} )', text)

    # Internal section markers - never return these to customers
    INTERNAL_MARKERS = ["agent rules", "strict agent", "internal", "do not share"]

    sections = []
    for raw in raw_sections:
        lines = raw.strip().splitlines()
        if not lines:
            continue
        title = lines[0].lstrip("#").strip()
        body  = "\n".join(lines[1:]).strip()

        # Filter out internal instruction sections
        title_lower = title.lower()
        if any(marker in title_lower for marker in INTERNAL_MARKERS):
            continue

        if body:
            sections.append({"title": title, "body": body})

    return sections


def _score(query: str, section: dict) -> float:
    """
    Relevance score: unique query-word hits in title (3×) + body (1×).
    Deduplication prevents high-frequency words inflating long sections.
    """
    query_words  = set(re.findall(r'\b\w+\b', query.lower()))
    title_words  = set(re.findall(r'\b\w+\b', section["title"].lower()))
    body_words   = set(re.findall(r'\b\w+\b', section["body"].lower()))

    # Stop-words to ignore (too generic)
    stop = {"the", "a", "an", "is", "i", "do", "how", "my", "to", "in",
            "for", "of", "and", "or", "with", "it", "can", "on", "this", "that"}
    query_words -= stop

    title_hits = sum(3 for w in title_words if w in query_words)
    body_hits  = sum(1 for w in body_words  if w in query_words)

    return float(title_hits + body_hits)


# pre-load once at import time
_SECTIONS: List[dict] = _load_sections(_DOCS_PATH)


def search(query: str, top_k: int = 3) -> List[SearchResult]:
    """
    Search product docs for query.
    Returns up to top_k SearchResult objects sorted by relevance.
    Returns empty list if nothing scores > 0.
    """
    if not query or not query.strip():
        return []

    scored = []
    for section in _SECTIONS:
        s = _score(query, section)
        if s > 0:
            scored.append(SearchResult(
                section_title=section["title"],
                content=section["body"],
                score=s,
            ))

    scored.sort(key=lambda r: r.score, reverse=True)
    return scored[:top_k]


def format_results(results: List[SearchResult]) -> str:
    """Format results into a clean string for the LLM prompt."""
    if not results:
        return "No relevant documentation found."

    parts = []
    for i, r in enumerate(results, 1):
        parts.append(
            f"[Doc {i}] {r['section_title'] if isinstance(r, dict) else r.section_title}\n"
            f"{r['content'] if isinstance(r, dict) else r.content}"
        )
    return "\n\n---\n\n".join(parts)
