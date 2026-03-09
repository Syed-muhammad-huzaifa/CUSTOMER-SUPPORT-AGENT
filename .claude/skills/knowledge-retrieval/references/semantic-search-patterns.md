# Semantic Search Patterns

Implementation patterns for vector similarity search using pgvector and embeddings.

## Core Concepts

### Vector Embeddings
- Transform text into high-dimensional vectors (typically 768 or 1536 dimensions)
- Semantically similar text → similar vectors
- Distance metrics: cosine similarity, euclidean distance, dot product

### pgvector Extension
- PostgreSQL extension for vector operations
- Supports indexing for fast similarity search
- Operators: `<->` (L2 distance), `<#>` (negative inner product), `<=>` (cosine distance)

---

## Database Schema

```sql
-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Knowledge base table
CREATE TABLE knowledge_base (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT,
    source_file TEXT,
    line_start INTEGER,
    line_end INTEGER,
    embedding vector(1536),  -- OpenAI ada-002 dimension
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Create index for fast similarity search
CREATE INDEX ON knowledge_base USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Alternative: HNSW index (better for high-dimensional vectors)
CREATE INDEX ON knowledge_base USING hnsw (embedding vector_cosine_ops);
```

---

## Embedding Generation

### Using OpenAI API

```python
import openai
from typing import List

async def generate_embedding(text: str, model: str = "text-embedding-ada-002") -> List[float]:
    """
    Generate embedding vector for text using OpenAI API.

    Args:
        text: Input text to embed
        model: Embedding model (ada-002 = 1536 dims, text-embedding-3-small = 1536 dims)

    Returns:
        List of floats representing the embedding vector
    """
    response = await openai.Embedding.acreate(
        input=text,
        model=model
    )
    return response['data'][0]['embedding']
```

### Using Sentence Transformers (Local)

```python
from sentence_transformers import SentenceTransformer
import numpy as np

# Load model once (cache for reuse)
model = SentenceTransformer('all-MiniLM-L6-v2')  # 384 dimensions

def generate_embedding_local(text: str) -> np.ndarray:
    """
    Generate embedding using local sentence transformer model.

    Pros: Free, fast, no API calls
    Cons: Lower quality than OpenAI, requires GPU for speed
    """
    return model.encode(text, convert_to_numpy=True)
```

---

## Vector Similarity Search

### Basic Cosine Similarity Search

```python
import asyncpg
from typing import List, Dict, Optional

async def vector_search(
    query_embedding: List[float],
    pool: asyncpg.Pool,
    category: Optional[str] = None,
    max_results: int = 5,
    threshold: float = 0.65
) -> List[Dict]:
    """
    Search knowledge base using vector similarity.

    Args:
        query_embedding: Query vector
        pool: Database connection pool
        category: Optional category filter
        max_results: Maximum results to return
        threshold: Minimum similarity score (0-1)

    Returns:
        List of results with title, content, score, source
    """
    async with pool.acquire() as conn:
        # Cosine similarity: 1 - cosine_distance
        # Higher score = more similar
        query = """
            SELECT
                id,
                title,
                content,
                category,
                line_start,
                line_end,
                1 - (embedding <=> $1::vector) as similarity
            FROM knowledge_base
            WHERE ($2::text IS NULL OR category = $2)
            AND (1 - (embedding <=> $1::vector)) >= $3
            ORDER BY embedding <=> $1::vector
            LIMIT $4
        """

        results = await conn.fetch(
            query,
            query_embedding,
            category,
            threshold,
            max_results
        )

        return [
            {
                "id": r["id"],
                "title": r["title"],
                "content": r["content"],
                "category": r["category"],
                "source_reference": f"lines {r['line_start']}-{r['line_end']}",
                "relevance_score": float(r["similarity"])
            }
            for r in results
        ]
```

### Hybrid Search (Vector + Keyword)

```python
async def hybrid_search(
    query_text: str,
    query_embedding: List[float],
    pool: asyncpg.Pool,
    category: Optional[str] = None,
    max_results: int = 5
) -> List[Dict]:
    """
    Combine vector similarity with keyword matching for better results.

    Strategy:
    1. Get top 20 results from vector search
    2. Boost scores for keyword matches
    3. Re-rank and return top N
    """
    async with pool.acquire() as conn:
        query = """
            WITH vector_results AS (
                SELECT
                    id,
                    title,
                    content,
                    category,
                    line_start,
                    line_end,
                    1 - (embedding <=> $1::vector) as vector_score,
                    ts_rank(to_tsvector('english', content), plainto_tsquery('english', $2)) as keyword_score
                FROM knowledge_base
                WHERE ($3::text IS NULL OR category = $3)
                ORDER BY embedding <=> $1::vector
                LIMIT 20
            )
            SELECT
                *,
                (vector_score * 0.7 + keyword_score * 0.3) as combined_score
            FROM vector_results
            ORDER BY combined_score DESC
            LIMIT $4
        """

        results = await conn.fetch(
            query,
            query_embedding,
            query_text,
            category,
            max_results
        )

        return [dict(r) for r in results]
```

---

## Query Preprocessing

### Text Normalization

```python
import re
from typing import str

def normalize_query(query: str) -> str:
    """
    Normalize query text before embedding generation.

    Steps:
    1. Lowercase
    2. Remove extra whitespace
    3. Remove special characters (keep alphanumeric + basic punctuation)
    4. Trim to reasonable length
    """
    # Lowercase
    query = query.lower()

    # Remove extra whitespace
    query = re.sub(r'\s+', ' ', query).strip()

    # Remove special characters (keep letters, numbers, spaces, ?, !)
    query = re.sub(r'[^a-z0-9\s\?\!]', '', query)

    # Trim to max length (embedding models have token limits)
    max_chars = 500
    if len(query) > max_chars:
        query = query[:max_chars]

    return query
```

### Query Expansion

```python
def expand_query(query: str) -> str:
    """
    Expand query with synonyms and related terms for better matching.

    Example:
    "how to assign" → "how to assign allocate delegate give"
    """
    expansions = {
        "assign": "assign allocate delegate give",
        "create": "create make add new",
        "delete": "delete remove erase",
        "edit": "edit modify change update",
        "find": "find search locate discover",
    }

    for term, expansion in expansions.items():
        if term in query:
            query = query.replace(term, expansion)

    return query
```

---

## Performance Optimization

### Connection Pooling

```python
import asyncpg

# Create pool once at startup
async def create_pool(database_url: str) -> asyncpg.Pool:
    """
    Create connection pool for database operations.

    Pool benefits:
    - Reuse connections (avoid connection overhead)
    - Handle concurrent requests
    - Automatic connection management
    """
    return await asyncpg.create_pool(
        database_url,
        min_size=5,
        max_size=20,
        command_timeout=60
    )

# Use pool for all queries
pool = await create_pool("postgresql://user:pass@localhost/db")
results = await vector_search(embedding, pool)
```

### Caching

```python
from functools import lru_cache
import hashlib

# Cache embeddings for common queries
@lru_cache(maxsize=1000)
def get_cached_embedding(query: str) -> List[float]:
    """
    Cache embeddings for frequently asked questions.

    Benefits:
    - Avoid redundant API calls
    - Faster response time
    - Lower costs
    """
    return generate_embedding(query)

# Cache search results (short TTL)
from cachetools import TTLCache
import time

search_cache = TTLCache(maxsize=100, ttl=300)  # 5 minute TTL

async def cached_search(query: str, **kwargs) -> List[Dict]:
    cache_key = hashlib.md5(f"{query}{kwargs}".encode()).hexdigest()

    if cache_key in search_cache:
        return search_cache[cache_key]

    results = await vector_search(**kwargs)
    search_cache[cache_key] = results
    return results
```

### Index Tuning

```sql
-- For small datasets (<100k rows): use ivfflat
CREATE INDEX ON knowledge_base USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- For large datasets (>100k rows): use HNSW
CREATE INDEX ON knowledge_base USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Analyze table for query planner
ANALYZE knowledge_base;

-- Monitor index usage
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
WHERE tablename = 'knowledge_base';
```

---

## Relevance Scoring

### Similarity Thresholds

```python
# Cosine similarity ranges from -1 to 1
# In practice with good embeddings: 0.5 to 1.0

RELEVANCE_THRESHOLDS = {
    "high": 0.85,      # Very relevant, high confidence
    "medium": 0.75,    # Relevant, good match
    "low": 0.65,       # Possibly relevant, lower confidence
    "minimum": 0.60    # Threshold for inclusion
}

def classify_relevance(score: float) -> str:
    """Classify relevance based on similarity score."""
    if score >= RELEVANCE_THRESHOLDS["high"]:
        return "high"
    elif score >= RELEVANCE_THRESHOLDS["medium"]:
        return "medium"
    elif score >= RELEVANCE_THRESHOLDS["low"]:
        return "low"
    else:
        return "not_relevant"
```

### Score Calibration

```python
def calibrate_score(raw_score: float, query_length: int, result_length: int) -> float:
    """
    Adjust similarity score based on query and result characteristics.

    Factors:
    - Very short queries (<5 words) → lower confidence
    - Very long results (>1000 chars) → may be less focused
    """
    adjusted_score = raw_score

    # Penalize very short queries
    if query_length < 5:
        adjusted_score *= 0.9

    # Penalize very long results
    if result_length > 1000:
        adjusted_score *= 0.95

    return adjusted_score
```

---

## Error Handling

### Graceful Degradation

```python
async def search_with_fallback(
    query: str,
    pool: asyncpg.Pool,
    **kwargs
) -> List[Dict]:
    """
    Search with fallback strategies if primary method fails.

    Fallback chain:
    1. Vector similarity search (primary)
    2. Keyword search (if embeddings fail)
    3. Simple substring match (last resort)
    """
    try:
        # Try vector search
        embedding = await generate_embedding(query)
        results = await vector_search(embedding, pool, **kwargs)

        if results:
            return results

    except Exception as e:
        logger.warning(f"Vector search failed: {e}, falling back to keyword search")

    try:
        # Fallback to keyword search
        results = await keyword_search(query, pool, **kwargs)

        if results:
            return results

    except Exception as e:
        logger.warning(f"Keyword search failed: {e}, falling back to substring match")

    # Last resort: simple substring match
    return await substring_search(query, pool, **kwargs)
```

---

## Testing & Validation

### Accuracy Testing

```python
def test_search_accuracy(test_cases: List[Dict]) -> float:
    """
    Test search accuracy against known queries and expected results.

    Test case format:
    {
        "query": "How to create recurring tasks?",
        "expected_lines": "50-56",
        "expected_category": "features"
    }
    """
    correct = 0
    total = len(test_cases)

    for case in test_cases:
        results = search(case["query"])

        if results and case["expected_lines"] in results[0]["source_reference"]:
            correct += 1

    accuracy = correct / total
    return accuracy

# Target: >85% accuracy
assert test_search_accuracy(test_cases) >= 0.85
```

### Performance Testing

```python
import time

async def test_search_performance(queries: List[str]) -> Dict:
    """
    Test search performance (response time).

    Target: <3 seconds per search
    """
    times = []

    for query in queries:
        start = time.time()
        await search(query)
        elapsed = time.time() - start
        times.append(elapsed)

    return {
        "avg_time": sum(times) / len(times),
        "max_time": max(times),
        "p95_time": sorted(times)[int(len(times) * 0.95)]
    }

# Assert performance targets
perf = await test_search_performance(test_queries)
assert perf["p95_time"] < 3.0  # 95th percentile under 3 seconds
```

---

## Best Practices

1. **Use appropriate embedding model**
   - OpenAI ada-002: Best quality, costs money
   - Sentence transformers: Free, good quality, requires GPU
   - Match model to your accuracy/cost requirements

2. **Tune relevance threshold**
   - Start with 0.65
   - Adjust based on false positive/negative rate
   - Higher threshold = fewer but more accurate results

3. **Implement caching**
   - Cache embeddings for common queries
   - Cache search results with short TTL
   - Reduces latency and costs

4. **Monitor and log**
   - Log all searches with scores
   - Track accuracy over time
   - Identify queries that fail to find results

5. **Regular reindexing**
   - Rebuild indexes periodically
   - Update embeddings when docs change
   - Maintain index statistics

6. **Fallback strategies**
   - Always have keyword search fallback
   - Handle API failures gracefully
   - Return helpful error messages
