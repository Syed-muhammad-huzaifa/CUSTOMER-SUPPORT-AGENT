-- Migration 003: Add pgvector HNSW Index
-- Enables fast semantic search over knowledge_base embeddings
-- Requires pgvector extension (installed in migration 001)

-- HNSW index for approximate nearest neighbor search
-- m=16: connections per layer (higher = better recall, more memory)
-- ef_construction=64: candidate list during build (higher = better accuracy, slower build)
-- vector_cosine_ops: cosine similarity distance operator
CREATE INDEX IF NOT EXISTS idx_knowledge_embedding ON knowledge_base
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
