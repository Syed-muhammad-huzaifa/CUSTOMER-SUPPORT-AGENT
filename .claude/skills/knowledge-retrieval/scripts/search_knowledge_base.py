#!/usr/bin/env python3
"""
Knowledge Retrieval Search Implementation

Pure semantic search for customer support documentation.
Returns relevant snippets with relevance scoring.

Purpose: Search product documentation and return relevant snippets
Inputs: query text
Outputs: relevant documentation snippets with scores
"""

import asyncio
import json
import logging
import re
import time
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Data Models
# ============================================================================

@dataclass
class SearchResult:
    """Single search result with snippet and metadata."""
    title: str
    content: str
    relevance_score: float
    source_reference: str
    category: str


@dataclass
class SearchResponse:
    """Complete search response."""
    results: List[SearchResult]
    query: str
    search_time_ms: float
    total_results: int


# ============================================================================
# Text Processing
# ============================================================================

def normalize_query(query: str) -> str:
    """Normalize query text before processing."""
    query = query.lower()
    query = re.sub(r'\s+', ' ', query).strip()
    max_chars = 500
    if len(query) > max_chars:
        query = query[:max_chars]
    return query


def extract_snippet(
    content: str,
    match_position: int = 0,
    max_chars: int = 500
) -> str:
    """
    Extract readable snippet from content.
    Uses sentence boundary detection for clean extraction.
    """
    sentences = re.split(r'(?<=[.!?])\s+', content)

    if not sentences:
        return content[:max_chars]

    if len(content) <= max_chars:
        return content.strip()

    # Find sentence containing match position
    char_count = 0
    match_sentence_idx = 0

    for i, sentence in enumerate(sentences):
        char_count += len(sentence)
        if char_count >= match_position:
            match_sentence_idx = i
            break

    # Build snippet around match sentence
    snippet_sentences = [sentences[match_sentence_idx]]
    snippet_len = len(snippet_sentences[0])

    # Add previous sentences
    i = match_sentence_idx - 1
    while i >= 0 and snippet_len < max_chars:
        snippet_sentences.insert(0, sentences[i])
        snippet_len += len(sentences[i])
        i -= 1

    # Add next sentences
    i = match_sentence_idx + 1
    while i < len(sentences) and snippet_len < max_chars:
        snippet_sentences.append(sentences[i])
        snippet_len += len(sentences[i])
        i += 1

    snippet = ' '.join(snippet_sentences)

    # Trim if still too long
    if len(snippet) > max_chars:
        snippet = snippet[:max_chars - 3] + "..."

    return snippet.strip()


# ============================================================================
# Keyword Search (Fallback for when vector search unavailable)
# ============================================================================

def keyword_search_simple(
    query: str,
    docs_content: str,
    max_results: int = 5,
    relevance_threshold: float = 0.65
) -> List[SearchResult]:
    """
    Simple keyword-based search.

    In production, this would be replaced with vector similarity search
    using Neon Postgres + pgvector.
    """
    query_normalized = normalize_query(query)
    query_terms = set(query_normalized.split())

    # Split docs into sections (by headers)
    sections = []
    current_section = {"title": "General", "content": "", "start_line": 1}
    lines = docs_content.split('\n')

    for i, line in enumerate(lines, 1):
        header_match = re.match(r'^#{1,6}\s+(.+)$', line)
        if header_match:
            if current_section["content"]:
                sections.append(current_section)
            current_section = {
                "title": header_match.group(1).strip(),
                "content": "",
                "start_line": i
            }
        else:
            current_section["content"] += line + "\n"

    if current_section["content"]:
        sections.append(current_section)

    # Score each section
    scored_sections = []
    for section in sections:
        content_lower = section["content"].lower()
        content_terms = set(content_lower.split())

        # Calculate term overlap
        matching_terms = query_terms & content_terms
        if not matching_terms:
            continue

        # Simple scoring: ratio of matching terms
        score = len(matching_terms) / len(query_terms)

        # Boost score if query appears as phrase
        if query_normalized in content_lower:
            score += 0.3

        scored_sections.append({
            "section": section,
            "score": min(score, 1.0)
        })

    # Sort by score and filter by threshold
    scored_sections.sort(key=lambda x: x["score"], reverse=True)
    scored_sections = [s for s in scored_sections if s["score"] >= relevance_threshold]
    top_sections = scored_sections[:max_results]

    # Convert to SearchResult objects
    results = []
    for item in top_sections:
        section = item["section"]
        snippet = extract_snippet(section["content"], max_chars=500)

        results.append(SearchResult(
            title=section["title"],
            content=snippet,
            relevance_score=item["score"],
            source_reference=f"line {section['start_line']}+",
            category="general"
        ))

    return results


# ============================================================================
# Main Search Function
# ============================================================================

async def knowledge_retrieval_search(
    query: str,
    docs_path: str,
    category: Optional[str] = None,
    max_results: int = 5,
    relevance_threshold: float = 0.65
) -> SearchResponse:
    """
    Main knowledge retrieval search function.

    Searches product documentation and returns relevant snippets.

    Args:
        query: Customer question
        docs_path: Path to product documentation file
        category: Optional category filter
        max_results: Maximum results to return (default 5)
        relevance_threshold: Minimum relevance score (default 0.65)

    Returns:
        SearchResponse with results and metadata
    """
    start_time = time.time()

    # Validate input
    if not query or not query.strip():
        return SearchResponse(
            results=[],
            query=query,
            search_time_ms=0,
            total_results=0
        )

    # Load documentation
    try:
        with open(docs_path, 'r', encoding='utf-8') as f:
            docs_content = f.read()
    except FileNotFoundError:
        logger.error(f"Documentation file not found: {docs_path}")
        elapsed_ms = (time.time() - start_time) * 1000
        return SearchResponse(
            results=[],
            query=query,
            search_time_ms=elapsed_ms,
            total_results=0
        )

    # Perform search
    # NOTE: In production, this would use vector embeddings + Neon Postgres
    # See references/semantic-search-patterns.md for implementation
    results = keyword_search_simple(query, docs_content, max_results, relevance_threshold)

    elapsed_ms = (time.time() - start_time) * 1000

    logger.info(f"Search completed: {len(results)} results in {elapsed_ms:.2f}ms")

    return SearchResponse(
        results=results,
        query=query,
        search_time_ms=elapsed_ms,
        total_results=len(results)
    )


# ============================================================================
# CLI Interface
# ============================================================================

async def main():
    """CLI interface for testing."""
    import argparse

    parser = argparse.ArgumentParser(description="Knowledge Retrieval Search")
    parser.add_argument("--query", required=True, help="Search query")
    parser.add_argument("--docs-path", required=True, help="Path to documentation file")
    parser.add_argument("--max-results", type=int, default=5, help="Maximum results")
    parser.add_argument("--threshold", type=float, default=0.65, help="Relevance threshold")

    args = parser.parse_args()

    response = await knowledge_retrieval_search(
        query=args.query,
        docs_path=args.docs_path,
        max_results=args.max_results,
        relevance_threshold=args.threshold
    )

    # Print results as JSON
    output = {
        "query": response.query,
        "search_time_ms": response.search_time_ms,
        "total_results": response.total_results,
        "results": [
            {
                "title": r.title,
                "content": r.content,
                "relevance_score": r.relevance_score,
                "source_reference": r.source_reference,
                "category": r.category
            }
            for r in response.results
        ]
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
