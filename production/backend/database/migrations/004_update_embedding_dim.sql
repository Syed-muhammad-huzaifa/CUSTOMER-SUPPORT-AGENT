-- Migration 004: Update embedding dimension from 384 (BGE-small) to 1024 (BGE-M3)
-- Drop existing HNSW index first (cannot alter column with index)
DROP INDEX IF EXISTS idx_knowledge_embedding;

-- Change vector dimension
ALTER TABLE knowledge_base
    ALTER COLUMN embedding TYPE VECTOR(1024);

-- Recreate HNSW index for 1024-dim cosine similarity
CREATE INDEX IF NOT EXISTS idx_knowledge_embedding ON knowledge_base
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
