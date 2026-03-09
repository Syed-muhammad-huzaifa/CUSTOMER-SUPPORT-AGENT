---
name: knowledge-retrieval
description: Searches product documentation using semantic understanding to return relevant, accurate answers to customer questions with relevance scoring and snippet extraction. This skill should be used when building customer support agents that need to retrieve information from knowledge bases or implement intelligent search functionality.
---

# Knowledge Retrieval Skill

Pure semantic search for customer support documentation using **Neon Postgres + pgvector** with relevance scoring and snippet extraction.

## What This Skill Does

- Searches product documentation stored in **Neon Postgres database**
- Uses **vector embeddings** for semantic similarity search
- Extracts relevant snippets (not entire documents)
- Scores results by relevance (0-1 scale)
- Returns structured results with source references
- Handles edge cases (empty queries, no results, malformed input)

## What This Skill Does NOT Do

- Read from local files (uses Neon Postgres database)
- Detect escalation keywords (use Escalation Decision Skill)
- Analyze sentiment (use Sentiment Analysis Skill)
- Format responses for channels (use Channel Adaptation Skill)
- Generate or hallucinate information not in documentation
- Modify or update documentation

---

## Before Implementation

Gather context to ensure successful implementation:

| Source | Gather |
|--------|--------|
| **Codebase** | Existing Neon Postgres connection, embedding model in use, API structure |
| **Conversation** | Neon connection string, database schema, table names |
| **Skill References** | Semantic search patterns from `references/` (pgvector, embeddings, Neon setup) |
| **User Guidelines** | Project-specific conventions, logging standards, error handling patterns |

**Critical**: This skill retrieves from **Neon Postgres database**, NOT local files.

Ensure all required context is gathered before implementing.
Only ask user for THEIR specific requirements (domain expertise is in this skill).

---

## Implementation Workflow

### Step 1: Query Validation

```
Input: query, category?, max_results?, relevance_threshold?
  ↓
Validate query
  - Empty? → Return empty results
  - Malformed? → Sanitize and normalize
  ↓
Normalize query text
  - Lowercase
  - Remove extra whitespace
  - Limit length (500 chars max)
```

### Step 2: Vector Similarity Search (Neon Postgres)

```
Query normalized and ready to search
  ↓
Generate embedding for query
  - Use same model as documentation embeddings (OpenAI ada-002 or similar)
  - Normalize vector (unit length)
  ↓
Connect to Neon Postgres
  - Use connection pooling (asyncpg)
  - SSL required for Neon
  ↓
Execute vector similarity search
  - SQL: SELECT title, content, category, line_start, line_end,
          1 - (embedding <=> $1::vector) as similarity
          FROM knowledge_base
          WHERE similarity >= $2
          ORDER BY embedding <=> $1::vector
          LIMIT $3
  - Relevance threshold: 0.65 minimum (configurable)
  - Apply category filter if provided
  - Limit: max_results (default 5)
```

### Step 3: Result Processing

```
Raw database results
  ↓
Filter by relevance threshold (≥0.65)
  ↓
Extract snippets from content field
  - Max 500 characters per result
  - Include context (surrounding sentences)
  - Preserve formatting (code blocks, lists)
  ↓
Deduplicate similar results
  - Compare content similarity
  - Keep highest-scoring version
  ↓
Format results:
  [
    {
      "title": "Section heading",
      "content": "Relevant snippet...",
      "relevance_score": 0.87,
      "source_reference": "lines 50-56",
      "category": "features"
    }
  ]
```

### Step 4: Return Response

```
Results formatted
  ↓
Log search for analytics
  - query, results_count, top_score, timestamp
  ↓
Return SearchResponse:
  - results: List[SearchResult]
  - query: original query
  - search_time_ms: elapsed time
  - total_results: count
```

---

## Integration Patterns

### As MCP Tool

```python
from mcp.server import Server
from mcp.types import Tool, TextContent

server = Server("customer-success-fte")

@server.tool("search_knowledge_base")
async def search_kb(
    query: str,
    category: str = None,
    max_results: int = 5
) -> str:
    """Search product documentation from Neon Postgres and return relevant snippets."""
    result = await knowledge_retrieval_search(
        query=query,
        category=category,
        max_results=max_results
    )
    return json.dumps(result)
```

### As OpenAI Agents SDK Function Tool

```python
from agents import function_tool
from pydantic import BaseModel, Field
from typing import Optional, List

class KnowledgeSearchInput(BaseModel):
    query: str = Field(description="Customer question to search for")
    category: Optional[str] = Field(None, description="Optional category filter")
    max_results: int = Field(5, description="Maximum results to return")
    relevance_threshold: float = Field(0.65, description="Minimum relevance score")

class SearchResult(BaseModel):
    title: str
    content: str
    relevance_score: float
    source_reference: str
    category: str

class KnowledgeSearchOutput(BaseModel):
    results: List[SearchResult]
    query: str
    search_time_ms: float
    total_results: int

@function_tool
async def search_knowledge_base(input: KnowledgeSearchInput) -> KnowledgeSearchOutput:
    """Search product documentation and return relevant snippets."""
    return await knowledge_retrieval_search(**input.dict())
```

class SearchResult(BaseModel):
    title: str
    content: str
    relevance_score: float
    source_reference: str
    category: str

class KnowledgeSearchOutput(BaseModel):
    results: List[SearchResult]
    query: str
    search_time_ms: float
    total_results: int

@function_tool
async def search_knowledge_base(input: KnowledgeSearchInput) -> KnowledgeSearchOutput:
    """Search product documentation and return relevant snippets."""
    return await knowledge_retrieval_search(**input.dict())
```

---

## Error Handling

| Error | Detection | Response |
|-------|-----------|----------|
| Empty query | `len(query.strip()) == 0` | Return empty results |
| No results found | `len(results) == 0` | Return empty results (caller decides next action) |
| Database unavailable | Connection error | Log error, return empty results with error flag |
| Embedding generation failed | API error | Fallback to keyword search with lower scores |
| Malformed query | Special chars, injection attempts | Sanitize: remove special chars, limit length |

---

## Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| Response time | <3 seconds | End-to-end (query → results) |
| Accuracy | >85% | Correct answer in top 5 results |
| Snippet quality | Readable | Complete sentences, proper context |
| Relevance scoring | Consistent | Scores reflect actual similarity |

---

## Testing Strategy

Use test cases from `assets/test-cases.json`:

```python
# Test successful retrieval
result = search("How to create recurring tasks?")
assert len(result["results"]) > 0
assert result["results"][0]["relevance_score"] >= 0.65

# Test successful retrieval
result = search("How to create recurring tasks?")
assert len(result["results"]) > 0
assert result["results"][0]["relevance_score"] >= 0.65

# Test empty query handling
result = search("")
assert len(result["results"]) == 0

# Test relevance scoring
result = search("bulk assign issues")
assert all(r["relevance_score"] >= 0.65 for r in result["results"])
```

---

## Implementation Checklist

Before deploying, verify:

- [ ] Embedding model matches documentation embeddings
- [ ] Relevance threshold tuned (0.65 default, adjust based on testing)
- [ ] Snippet extraction preserves formatting
- [ ] Deduplication logic prevents redundant results
- [ ] Logging captures all searches for analytics
- [ ] Error handling covers all edge cases
- [ ] Performance meets <3 second target
- [ ] Test suite passes with >85% accuracy
- [ ] Integration tested with MCP server and OpenAI SDK
- [ ] Database connection pooling configured (for Neon Postgres)

---

## Reference Files

| File | Purpose |
|------|---------|
| `references/semantic-search-patterns.md` | Vector similarity, embeddings, pgvector implementation |
| `references/snippet-extraction.md` | Best practices for extracting readable snippets |
| `scripts/search_knowledge_base.py` | Reference implementation with keyword search |
| `assets/test-cases.json` | Test cases from sample customer tickets |

---

## Quick Start

When implementing knowledge retrieval:

1. **Connect to Neon Postgres** with SSL and connection pooling (asyncpg)

2. **Generate query embedding** using the same model as documentation embeddings (OpenAI ada-002 or similar)

3. **Execute vector similarity search**:
   ```sql
   SELECT title, content, category, line_start, line_end,
          1 - (embedding <=> $1::vector) as similarity
   FROM knowledge_base
   WHERE similarity >= $2
   ORDER BY embedding <=> $1::vector
   LIMIT $3
   ```

4. **Extract and return snippets** (max 500 chars per result)

5. **Return structured output**:
   ```json
   {
     "results": [
       {
         "title": "Section heading",
         "content": "Relevant snippet...",
         "relevance_score": 0.87,
         "source_reference": "lines 50-56",
         "category": "features"
       }
     ],
     "query": "original query",
     "search_time_ms": 245.3,
     "total_results": 3
   }
   ```

**Implementation guidance**: See `references/semantic-search-patterns.md` for pgvector setup and `scripts/search_knowledge_base.py` for a reference implementation pattern showing keyword search fallback.

