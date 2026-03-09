# Data Model: Customer Success FTE

**Feature**: Customer Success FTE
**Date**: 2026-03-03
**Database**: PostgreSQL 16 with pgvector extension
**Source**: Official Hackathon Documentation Schema

---

## Overview

This document defines the complete data model for the Customer Success FTE system, based on the official hackathon schema with updates for BGE-small-en-v1.5 embeddings (384 dimensions).

## Entity Relationship Diagram

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│  Customer   │────────<│ Conversation │>────────│   Ticket    │
│             │         │              │         │             │
│     id      │         │      id      │         │     id      │
│   email     │         │ customer_id  │         │conversation_│
│   phone     │         │initial_channel│        │     id      │
│   name      │         │   status     │         │   status    │
└──────┬──────┘         └──────┬───────┘         └─────────────┘
       │                       │
       │                       │
       ├───────────────────────┤
       │                       │
       ▼                       ▼
┌──────────────────┐    ┌─────────────┐
│CustomerIdentifier│    │   Message   │
│                  │    │             │
│  customer_id     │    │     id      │
│  identifier_type │    │conversation_│
│  identifier_value│    │     id      │
│   verified       │    │   content   │
└──────────────────┘    │   channel   │
                        └─────────────┘

                        ┌──────────────────┐
                        │ KnowledgeBase    │
                        │                  │
                        │       id         │
                        │     title        │
                        │    content       │
                        │   embedding      │
                        └──────────────────┘
```

---

## Core Entities

### 1. Customers Table

**Purpose**: Unified customer database across all channels

**Schema**:
```sql
CREATE TABLE customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE,
    phone VARCHAR(50),
    name VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Indexes
CREATE INDEX idx_customers_email ON customers(email);
```

**Fields**:
- `id`: Unique customer identifier (UUID)
- `email`: Customer email address (unique, nullable)
- `phone`: Customer phone number (nullable)
- `name`: Customer full name
- `created_at`: First contact timestamp
- `metadata`: Additional customer data (JSONB for flexibility)

**Validation Rules**:
- Email must be unique if provided
- At least one of email or phone should be provided (enforced at application level)

---

### 2. Customer Identifiers Table

**Purpose**: Cross-channel identity matching and verification

**Schema**:
```sql
CREATE TABLE customer_identifiers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id),
    identifier_type VARCHAR(50) NOT NULL, -- 'email', 'phone', 'whatsapp'
    identifier_value VARCHAR(255) NOT NULL,
    verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(identifier_type, identifier_value)
);

-- Indexes
CREATE INDEX idx_customer_identifiers_value ON customer_identifiers(identifier_value);
```

**Fields**:
- `id`: Unique identifier
- `customer_id`: Reference to customers table
- `identifier_type`: Type of identifier ('email', 'phone', 'whatsapp')
- `identifier_value`: The identifier value (normalized)
- `verified`: Whether identifier has been verified
- `created_at`: When identifier was linked

**Validation Rules**:
- Combination of `identifier_type` and `identifier_value` must be unique
- `customer_id` must reference existing customer

---

### 3. Conversations Table

**Purpose**: Tracks conversation lifecycle across channels

**Schema**:
```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id),
    initial_channel VARCHAR(50) NOT NULL, -- 'email', 'whatsapp', 'web_form'
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    ended_at TIMESTAMP WITH TIME ZONE,
    status VARCHAR(50) DEFAULT 'active',
    sentiment_score DECIMAL(3,2),
    resolution_type VARCHAR(50),
    escalated_to VARCHAR(255),
    metadata JSONB DEFAULT '{}'
);

-- Indexes
CREATE INDEX idx_conversations_customer ON conversations(customer_id);
CREATE INDEX idx_conversations_status ON conversations(status);
CREATE INDEX idx_conversations_channel ON conversations(initial_channel);
```

**Fields**:
- `id`: Unique conversation identifier
- `customer_id`: Reference to customer
- `initial_channel`: Channel where conversation started ('email', 'whatsapp', 'web_form')
- `started_at`: Conversation start timestamp
- `ended_at`: Conversation end timestamp (nullable)
- `status`: Current state ('active', 'resolved', 'escalated', 'closed')
- `sentiment_score`: Average sentiment (0.00 to 1.00)
- `resolution_type`: How conversation was resolved ('auto_resolved', 'escalated', 'timeout')
- `escalated_to`: Human agent assigned (if escalated)
- `metadata`: Additional conversation data

**State Transitions**:
```
active → resolved → closed
  ↓
escalated → resolved → closed
```

---

### 4. Messages Table

**Purpose**: Individual messages within conversations with channel tracking

**Schema**:
```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id),
    channel VARCHAR(50) NOT NULL, -- 'email', 'whatsapp', 'web_form'
    direction VARCHAR(20) NOT NULL, -- 'inbound', 'outbound'
    role VARCHAR(20) NOT NULL, -- 'customer', 'agent', 'system'
    content TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    tokens_used INTEGER,
    latency_ms INTEGER,
    tool_calls JSONB DEFAULT '[]',
    channel_message_id VARCHAR(255), -- External ID (Gmail message ID, Twilio SID)
    delivery_status VARCHAR(50) DEFAULT 'pending' -- 'pending', 'sent', 'delivered', 'failed'
);

-- Indexes
CREATE INDEX idx_messages_conversation ON messages(conversation_id);
CREATE INDEX idx_messages_channel ON messages(channel);
```

**Fields**:
- `id`: Unique message identifier
- `conversation_id`: Reference to conversation
- `channel`: Channel used ('email', 'whatsapp', 'web_form')
- `direction`: Message direction ('inbound', 'outbound')
- `role`: Who sent the message ('customer', 'agent', 'system')
- `content`: Message text
- `created_at`: Message timestamp
- `tokens_used`: LLM tokens consumed (for cost tracking)
- `latency_ms`: Processing latency in milliseconds
- `tool_calls`: Array of tool calls made by agent (JSONB)
- `channel_message_id`: External message ID for tracking
- `delivery_status`: Delivery state ('pending', 'sent', 'delivered', 'failed')

**Validation Rules**:
- `content` cannot be empty
- `conversation_id` must reference existing conversation
- `direction` must be 'inbound' or 'outbound'
- `role` must be 'customer', 'agent', or 'system'

---

### 5. Tickets Table

**Purpose**: Support ticket tracking linked to conversations

**Schema**:
```sql
CREATE TABLE tickets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id),
    customer_id UUID REFERENCES customers(id),
    source_channel VARCHAR(50) NOT NULL,
    category VARCHAR(100),
    priority VARCHAR(20) DEFAULT 'medium',
    status VARCHAR(50) DEFAULT 'open',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolution_notes TEXT
);

-- Indexes
CREATE INDEX idx_tickets_status ON tickets(status);
CREATE INDEX idx_tickets_channel ON tickets(source_channel);
```

**Fields**:
- `id`: Unique ticket identifier
- `conversation_id`: Reference to conversation
- `customer_id`: Reference to customer
- `source_channel`: Channel where ticket originated
- `category`: Ticket category ('technical', 'billing', 'general', etc.)
- `priority`: Urgency level ('low', 'medium', 'high', 'urgent', 'critical')
- `status`: Current state ('open', 'in_progress', 'resolved', 'closed')
- `created_at`: Ticket creation timestamp
- `resolved_at`: Resolution timestamp
- `resolution_notes`: How ticket was resolved

**State Transitions**:
```
open → in_progress → resolved → closed
```

---

### 6. Knowledge Base Table

**Purpose**: Product documentation with semantic search embeddings

**Schema**:
```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE knowledge_base (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    category VARCHAR(100),
    embedding VECTOR(384), -- BGE-small-en-v1.5 (BAAI)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- HNSW index for fast approximate nearest neighbor search
CREATE INDEX idx_knowledge_embedding ON knowledge_base
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
```

**Fields**:
- `id`: Unique entry identifier
- `title`: Document title (max 500 chars)
- `content`: Full document text
- `category`: Document category (e.g., "features", "troubleshooting")
- `embedding`: 384-dimensional vector for semantic search (BGE-small-en-v1.5)
- `created_at`: Creation timestamp
- `updated_at`: Last modification timestamp

**Validation Rules**:
- `title` and `content` cannot be empty
- `embedding` must be 384 dimensions

**Index Configuration**:
- HNSW index for fast approximate nearest neighbor search
- `m = 16`: Number of connections per layer
- `ef_construction = 64`: Size of dynamic candidate list during construction
- Cosine similarity for distance metric

---

### 7. Channel Configurations Table

**Purpose**: Store channel-specific settings and credentials

**Schema**:
```sql
CREATE TABLE channel_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    channel VARCHAR(50) UNIQUE NOT NULL,
    enabled BOOLEAN DEFAULT TRUE,
    config JSONB NOT NULL, -- API keys, webhook URLs, etc.
    response_template TEXT,
    max_response_length INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Fields**:
- `id`: Unique configuration identifier
- `channel`: Channel name ('email', 'whatsapp', 'web_form')
- `enabled`: Whether channel is active
- `config`: Channel-specific configuration (API keys, webhook URLs, etc.)
- `response_template`: Default response template for channel
- `max_response_length`: Maximum response length for channel
- `created_at`: Configuration creation timestamp

**Example Config JSONB**:
```json
{
  "api_key": "...",
  "webhook_url": "https://api.flowforge.app/webhooks/gmail",
  "from_address": "support@flowforge.app",
  "signature": "FlowForge Support Team"
}
```

---

### 8. Agent Metrics Table

**Purpose**: Track agent performance and operational metrics

**Schema**:
```sql
CREATE TABLE agent_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(10,4) NOT NULL,
    channel VARCHAR(50), -- Optional: channel-specific metrics
    dimensions JSONB DEFAULT '{}',
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Fields**:
- `id`: Unique metric identifier
- `metric_name`: Name of metric ('response_time', 'sentiment', 'escalation_rate', etc.)
- `metric_value`: Numeric value
- `channel`: Optional channel filter
- `dimensions`: Additional metric dimensions (JSONB)
- `recorded_at`: Metric timestamp

**Example Metrics**:
- `response_time`: Average response time in seconds
- `sentiment`: Average sentiment score
- `escalation_rate`: Percentage of conversations escalated
- `resolution_rate`: Percentage of conversations auto-resolved
- `tokens_used`: Total LLM tokens consumed

---

## Semantic Search Query Pattern

```python
from sentence_transformers import SentenceTransformer
import asyncpg

# Initialize embedding model (load once at startup)
embedding_model = SentenceTransformer('BAAI/bge-small-en-v1.5')

async def search_knowledge_base(query: str, threshold: float = 0.8, max_results: int = 5):
    # Generate embedding locally (384 dimensions)
    embedding = embedding_model.encode(query, normalize_embeddings=True).tolist()

    # Query with similarity threshold
    async with db_pool.acquire() as conn:
        results = await conn.fetch("""
            SELECT
                id,
                title,
                content,
                category,
                1 - (embedding <=> $1::vector) as similarity
            FROM knowledge_base
            WHERE 1 - (embedding <=> $1::vector) > $2
            ORDER BY embedding <=> $1::vector
            LIMIT $3
        """, embedding, threshold, max_results)

    return results
```

---

## Migration Strategy

### Initial Schema Setup

```bash
# Run migrations in order
psql -U app_user -d customer_success -f migrations/001_initial_schema.sql
psql -U app_user -d customer_success -f migrations/002_add_indexes.sql
psql -U app_user -d customer_success -f migrations/003_add_pgvector.sql
```

### Seed Knowledge Base

```bash
python scripts/seed_knowledge_base.py --source context/product-docs.md
```

---

## Key Differences from Original Design

1. **Simplified Customer Table**: Removed `last_seen`, `total_messages` (can be computed)
2. **No Escalations Table**: Escalation tracked in `conversations.escalated_to`
3. **Added Channel Configs**: Centralized channel configuration
4. **Added Agent Metrics**: Performance tracking table
5. **Messages Table Enhanced**: Added `tokens_used`, `latency_ms`, `tool_calls`, `delivery_status`
6. **Embedding Dimensions**: Updated from 1536 to 384 (BGE-small-en-v1.5)
7. **Index Type**: Changed from ivfflat to hnsw (better performance)

---

**Data Model Status**: ✅ UPDATED to match official hackathon schema
**Embedding Model**: BGE-small-en-v1.5 (384 dimensions, local, free)
**Index Type**: HNSW (optimized for performance)
