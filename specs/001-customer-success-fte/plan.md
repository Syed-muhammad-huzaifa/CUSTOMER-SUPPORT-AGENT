# Implementation Plan: Customer Success FTE

**Branch**: `001-customer-success-fte` | **Date**: 2026-03-02 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-customer-success-fte/spec.md`

**Note**: This plan transforms the incubation prototype into a production-grade, scalable Customer Success AI agent operating 24/7 across three channels (Email, WhatsApp, Web Form) with Kafka event streaming and Kubernetes orchestration.

## Summary

Build a production-ready Customer Success Full-Time Equivalent (FTE) that autonomously handles routine customer support queries across Email (Gmail), WhatsApp, and Web Form channels with intelligent escalation, cross-channel identity resolution, and 24/7 availability. The system processes customer inquiries through Kafka event streams, maintains conversation state in PostgreSQL, performs semantic knowledge base search with pgvector, and scales horizontally on Kubernetes to handle 100+ concurrent interactions with <3 second response times and 99.9% uptime.

**Technical Approach**: Transform the working MCP-based prototype into OpenAI Agents SDK with LiteLLM implementation, FastAPI webhooks, Kafka message queuing, PostgreSQL persistence, and Kubernetes deployment. Use LiteLLM for multi-provider LLM support (Groq, Anthropic, local models) and BGE-small-en-v1.5 for semantic search embeddings. Leverage proven system prompts, escalation rules, and channel formatters from incubation phase (51 sample tickets analyzed, 42% auto-resolution rate achieved).

## Technical Context

**Language/Version**: Python 3.11+ (async/await support, modern type hints)
**Primary Dependencies**:
- OpenAI Agents SDK (agent orchestration)
- LiteLLM (multi-provider LLM interface - Groq, Anthropic, Ollama, etc.)
- sentence-transformers (BGE-small-en-v1.5 embeddings, 384 dimensions)
- FastAPI 0.109+ (webhooks, REST API)
- PostgreSQL 16 + pgvector (persistence, semantic search)
- Apache Kafka 3.6+ (event streaming)
- asyncpg (async PostgreSQL driver)
- Pydantic 2.x (data validation)
- httpx (async HTTP client)

**Storage**:
- PostgreSQL 16 with pgvector extension (customers, tickets, conversations, messages, knowledge base embeddings)
- Kafka topics (customer-messages-inbound, agent-responses-outbound, escalations, metrics)

**Testing**:
- pytest + pytest-asyncio (unit, integration tests)
- httpx.AsyncClient (API testing)
- locust (load testing)
- Contract tests for channel integrations

**Target Platform**:
- Kubernetes 1.28+ (minikube for local, cloud for production)
- Linux containers (Docker)
- Multi-pod deployment (API pods, worker pods, stateful sets)

**Project Type**: Distributed microservices (API layer + worker layer + stateful storage)

**Performance Goals**:
- Processing: <3 seconds per message
- End-to-end delivery: <30 seconds
- Throughput: 100+ concurrent customer interactions
- Knowledge base search: <500ms with relevance threshold 0.8
- Uptime: 99.9% over 24-hour test

**Constraints**:
- Email responses: 500 words max
- WhatsApp responses: 300 characters preferred (split if longer)
- Web form responses: 300 words max
- Max 2 knowledge base searches per ticket
- Sentiment escalation threshold: <0.25
- No message loss during pod restarts
- GDPR compliance for customer data

**Scale/Scope**:
- 5,200 active teams, 118,000 monthly active users
- 3 communication channels (Email, WhatsApp, Web Form)
- 15 escalation reason codes
- 51 sample tickets analyzed during incubation
- Target: 40-50% auto-resolution rate, <20% escalation rate

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Note**: No project constitution file exists yet. This is the first production feature for the Customer Success FTE system. Constitution principles will be established during implementation based on hackathon requirements and production best practices.

**Key Architectural Principles** (to be formalized):
- ✅ **Event-Driven Architecture**: Kafka for decoupled message processing
- ✅ **Stateless Workers**: Agent workers can scale horizontally
- ✅ **Idempotent Operations**: Message processing can be retried safely
- ✅ **Fail-Safe Escalation**: When in doubt, escalate to human
- ✅ **Channel Abstraction**: Unified message processing regardless of source
- ✅ **Test-First for Critical Paths**: Escalation rules, sentiment analysis, identity resolution

**No violations to justify** - greenfield project establishing patterns.

## Project Structure

### Documentation (this feature)

```text
specs/001-customer-success-fte/
├── spec.md                      # Feature specification (COMPLETE)
├── transition-checklist.md      # Incubation discoveries (COMPLETE)
├── checklists/
│   └── requirements.md          # Spec validation (COMPLETE)
├── plan.md                      # This file (IN PROGRESS)
├── research.md                  # Phase 0 output (TO BE CREATED)
├── data-model.md                # Phase 1 output (TO BE CREATED)
├── quickstart.md                # Phase 1 output (TO BE CREATED)
├── contracts/                   # Phase 1 output (TO BE CREATED)
│   ├── openapi.yaml            # REST API contracts
│   ├── kafka-topics.yaml       # Event schemas
│   └── database-schema.sql     # PostgreSQL schema
└── tasks.md                     # Phase 2 output (/sp.tasks - NOT created by /sp.plan)
```

### Reusable Skills (repository root - ALREADY CREATED)

**Location**: `.claude/skills/` (created during prototype phase)

These production-grade skills are invoked by the customer support agent as needed:

```text
.claude/skills/
├── sentiment-analysis/          # Real-time sentiment detection
│   ├── SKILL.md                # Analyzes customer message sentiment
│   └── references/             # Sentiment scoring patterns
│
├── escalation-decision/         # Final escalation decisions
│   ├── SKILL.md                # Makes escalation decisions based on context
│   └── references/             # Escalation rules and triggers
│
├── channel-adaptation/          # Channel-specific formatting
│   ├── SKILL.md                # Formats responses for email/WhatsApp/web
│   └── references/             # Channel formatting patterns
│
├── customer-identification/     # Cross-channel identity resolution
│   ├── SKILL.md                # Unifies customer identity across channels
│   └── references/             # Identity matching algorithms
│
└── knowledge-retrieval/         # Semantic search over knowledge base
    ├── SKILL.md                # Searches product docs with relevance scoring
    └── references/             # Search patterns and ranking
```

**Integration Pattern**:
- Agent invokes skills via Skill tool when needed
- Skills are stateless and reusable across conversations
- Each skill has embedded domain expertise in references/
- Skills return structured data for agent decision-making

### Source Code (repository root)

```text
production/
├── agent/
│   ├── __init__.py
│   ├── customer_success_agent.py    # OpenAI Agents SDK agent definition
│   ├── tools.py                     # @function_tool decorated functions
│   ├── prompts.py                   # System prompts (from transition checklist)
│   ├── skill_integrations.py        # Wrappers for invoking .claude/skills/
│   └── formatters.py                # Channel-specific response formatting (legacy, use channel-adaptation skill)
│
├── channels/
│   ├── __init__.py
│   ├── gmail_handler.py             # Gmail API + Pub/Sub webhook
│   ├── whatsapp_handler.py          # Twilio WhatsApp webhook
│   └── web_form_handler.py          # Web form submission handler
│
├── workers/
│   ├── __init__.py
│   ├── message_processor.py         # Kafka consumer + agent orchestration
│   └── metrics_collector.py         # Background metrics aggregation
│
├── api/
│   ├── __init__.py
│   ├── main.py                      # FastAPI application
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── webhooks.py              # Gmail/Twilio webhook endpoints
│   │   ├── web_form.py              # Web form submission endpoint
│   │   └── health.py                # Health check endpoints
│   └── middleware.py                # Logging, error handling
│
├── database/
│   ├── schema.sql                   # PostgreSQL schema with pgvector
│   ├── migrations/                  # Database migration scripts
│   │   ├── 001_initial_schema.sql
│   │   ├── 002_add_indexes.sql
│   │   └── 003_add_pgvector.sql
│   ├── queries.py                   # Database access layer
│   └── connection.py                # Connection pool management
│
├── kafka/
│   ├── __init__.py
│   ├── topics.py                    # Topic definitions and schemas
│   ├── producer.py                  # Event publishing
│   └── consumer.py                  # Base consumer class
│
├── web_form/
│   ├── index.html                   # Support form UI
│   ├── styles.css                   # Form styling
│   └── script.js                    # Form validation + submission
│
├── tests/
│   ├── __init__.py
│   ├── test_agent.py                # Agent logic tests
│   ├── test_tools.py                # Tool function tests
│   ├── test_channels.py             # Channel handler tests
│   ├── test_formatters.py           # Response formatting tests
│   ├── test_e2e.py                  # End-to-end integration tests
│   ├── test_multichannel.py         # Cross-channel tests
│   └── fixtures/
│       ├── sample_tickets.json      # Test data from incubation
│       └── mock_responses.json      # Mock API responses
│
├── k8s/
│   ├── namespace.yaml
│   ├── configmap.yaml               # Configuration
│   ├── secrets.yaml                 # Sensitive data (template)
│   ├── postgres-statefulset.yaml    # PostgreSQL deployment
│   ├── kafka-deployment.yaml        # Kafka cluster
│   ├── api-deployment.yaml          # FastAPI pods (3 replicas)
│   ├── worker-deployment.yaml       # Agent worker pods (5 replicas)
│   ├── api-service.yaml             # API service
│   ├── ingress.yaml                 # External access
│   └── hpa.yaml                     # Horizontal pod autoscaling
│
├── Dockerfile                       # Multi-stage build
├── docker-compose.yml               # Local development environment
├── pyproject.toml                   # uv package configuration
├── uv.lock                          # Dependency lock file
├── .env.example                     # Environment variables template
└── README.md                        # Production setup guide
```

**Structure Decision**: Distributed microservices architecture chosen to support:
1. **Horizontal Scaling**: API and worker pods scale independently based on load
2. **Fault Isolation**: Channel webhook failures don't affect message processing
3. **Event-Driven**: Kafka decouples intake from processing, enabling retry and replay
4. **Stateless Workers**: Agent workers are stateless, enabling easy scaling and recovery
5. **Multi-Channel**: Each channel has dedicated handler, unified by Kafka topics

## Complexity Tracking

**No violations to justify** - This is a greenfield production implementation following industry-standard patterns for event-driven microservices. All architectural decisions align with scalability, reliability, and maintainability requirements.

---

## Phase 0: Research & Discovery

### Research Tasks

**R1: LiteLLM + OpenAI Agents SDK Production Patterns**
- **Question**: How to structure production agents with OpenAI Agents SDK using LiteLLM for multi-provider support?
- **Research Areas**:
  - LiteLLM configuration for multiple providers (Groq, Anthropic, Ollama, etc.)
  - Agent lifecycle management (initialization, context, cleanup)
  - Tool execution patterns (@function_tool best practices)
  - Error handling and retry strategies
  - Context management across async operations
  - Production deployment patterns
  - Cost optimization through provider switching
- **Output**: `research.md` section on agent architecture with LiteLLM

**R2: Kafka Event Streaming for Customer Support**
- **Question**: What Kafka topic design and consumer patterns work best for multi-channel customer support?
- **Research Areas**:
  - Topic partitioning strategy (by customer_id vs channel vs round-robin)
  - Message ordering guarantees needed
  - Dead letter queue handling for failed messages
  - Exactly-once vs at-least-once semantics
  - Consumer group configuration for worker scaling
- **Output**: `research.md` section on event streaming architecture

**R3: PostgreSQL + pgvector for Semantic Search**
- **Question**: How to optimize pgvector for knowledge base search with <500ms latency?
- **Research Areas**:
  - Index types (IVFFlat vs HNSW) and parameters
  - Embedding model selection (BGE-small-en-v1.5, 384 dimensions, free/local)
  - Query optimization for similarity search
  - Caching strategies for frequent queries
  - Connection pooling for async operations
- **Output**: `research.md` section on semantic search optimization with BGE embeddings

**R4: Gmail API + Pub/Sub Integration**
- **Question**: How to reliably receive and send Gmail messages at scale?
- **Research Areas**:
  - Gmail API watch() vs polling trade-offs
  - Pub/Sub webhook authentication and verification
  - Rate limiting and quota management
  - Email parsing (MIME, attachments, threading)
  - Sending formatted HTML emails
- **Output**: `research.md` section on Gmail integration

**R5: Twilio WhatsApp Business API**
- **Question**: How to handle WhatsApp message bursts and maintain conversation context?
- **Research Areas**:
  - Webhook signature verification
  - Message deduplication
  - Burst message merging (8-12 second window)
  - Character limits and message splitting
  - Media message handling (images, documents)
- **Output**: `research.md` section on WhatsApp integration

**R6: Kubernetes Deployment for 99.9% Uptime**
- **Question**: What K8s patterns ensure no message loss during pod restarts?
- **Research Areas**:
  - StatefulSet vs Deployment for different components
  - PodDisruptionBudget configuration
  - Graceful shutdown handling (SIGTERM)
  - Health checks (liveness, readiness, startup probes)
  - Horizontal Pod Autoscaling triggers
- **Output**: `research.md` section on K8s reliability patterns

**R7: Cross-Channel Identity Resolution**
- **Question**: How to safely link customer identities across email, phone, and web form?
- **Research Areas**:
  - Confidence scoring for identity matches
  - Fuzzy matching algorithms (email typos, name variations)
  - Privacy considerations (GDPR, data minimization)
  - Conflict resolution (duplicate customers)
  - Phone number normalization (E.164 format)
- **Output**: `research.md` section on identity resolution

### Research Consolidation

All research findings will be documented in `specs/001-customer-success-fte/research.md` with:
- **Decision**: Technology/pattern chosen
- **Rationale**: Why this approach
- **Alternatives Considered**: What else was evaluated
- **Trade-offs**: Pros and cons
- **Implementation Notes**: Key details for Phase 1

---

## Phase 1: Design & Contracts

### 1.1 Data Model Design

**Output**: `specs/001-customer-success-fte/data-model.md`

**Core Entities** (from official hackathon schema):

**Customer**
- `id` (UUID, primary key)
- `email` (VARCHAR(255), unique, nullable)
- `phone` (VARCHAR(50), nullable)
- `name` (VARCHAR(255), nullable)
- `created_at` (TIMESTAMP WITH TIME ZONE)
- `metadata` (JSONB)
- **Indexes**: email

**CustomerIdentifier**
- `id` (UUID, primary key)
- `customer_id` (UUID, foreign key)
- `identifier_type` (VARCHAR(50): 'email', 'phone', 'whatsapp')
- `identifier_value` (VARCHAR(255), not null)
- `verified` (BOOLEAN, default false)
- `created_at` (TIMESTAMP WITH TIME ZONE)
- **Constraint**: Unique(identifier_type, identifier_value)
- **Indexes**: identifier_value

**Conversation**
- `id` (UUID, primary key)
- `customer_id` (UUID, foreign key)
- `initial_channel` (VARCHAR(50): 'email', 'whatsapp', 'web_form')
- `started_at` (TIMESTAMP WITH TIME ZONE)
- `ended_at` (TIMESTAMP WITH TIME ZONE, nullable)
- `status` (VARCHAR(50): 'active', 'resolved', 'escalated', 'closed')
- `sentiment_score` (DECIMAL(3,2))
- `resolution_type` (VARCHAR(50), nullable)
- `escalated_to` (VARCHAR(255), nullable)
- `metadata` (JSONB)
- **Indexes**: customer_id, status, initial_channel

**Message**
- `id` (UUID, primary key)
- `conversation_id` (UUID, foreign key)
- `channel` (VARCHAR(50): 'email', 'whatsapp', 'web_form')
- `direction` (VARCHAR(20): 'inbound', 'outbound')
- `role` (VARCHAR(20): 'customer', 'agent', 'system')
- `content` (TEXT, not null)
- `created_at` (TIMESTAMP WITH TIME ZONE)
- `tokens_used` (INTEGER, nullable)
- `latency_ms` (INTEGER, nullable)
- `tool_calls` (JSONB, default '[]')
- `channel_message_id` (VARCHAR(255), nullable)
- `delivery_status` (VARCHAR(50): 'pending', 'sent', 'delivered', 'failed')
- **Indexes**: conversation_id, channel

**Ticket**
- `id` (UUID, primary key)
- `conversation_id` (UUID, foreign key)
- `customer_id` (UUID, foreign key)
- `source_channel` (VARCHAR(50), not null)
- `category` (VARCHAR(100), nullable)
- `priority` (VARCHAR(20): 'low', 'medium', 'high', 'urgent', 'critical')
- `status` (VARCHAR(50): 'open', 'in_progress', 'resolved', 'closed')
- `created_at` (TIMESTAMP WITH TIME ZONE)
- `resolved_at` (TIMESTAMP WITH TIME ZONE, nullable)
- `resolution_notes` (TEXT, nullable)
- **Indexes**: status, source_channel

**KnowledgeBase**
- `id` (UUID, primary key)
- `title` (VARCHAR(500), not null)
- `content` (TEXT, not null)
- `category` (VARCHAR(100), nullable)
- `embedding` (VECTOR(384), BGE-small-en-v1.5 for semantic search)
- `created_at` (TIMESTAMP WITH TIME ZONE)
- `updated_at` (TIMESTAMP WITH TIME ZONE)
- **Indexes**: HNSW index on embedding (vector_cosine_ops)

**ChannelConfig**
- `id` (UUID, primary key)
- `channel` (VARCHAR(50), unique, not null)
- `enabled` (BOOLEAN, default true)
- `config` (JSONB, not null - API keys, webhook URLs, etc.)
- `response_template` (TEXT, nullable)
- `max_response_length` (INTEGER, nullable)
- `created_at` (TIMESTAMP WITH TIME ZONE)

**AgentMetrics**
- `id` (UUID, primary key)
- `metric_name` (VARCHAR(100), not null)
- `metric_value` (DECIMAL(10,4), not null)
- `channel` (VARCHAR(50), nullable - for channel-specific metrics)
- `dimensions` (JSONB, default '{}')
- `recorded_at` (TIMESTAMP WITH TIME ZONE)

---
---

### 1.2 API Contracts

**Output**: `specs/001-customer-success-fte/contracts/openapi.yaml`

**REST API Endpoints**:

```yaml
POST /webhooks/gmail
  - Receives Gmail Pub/Sub notifications
  - Validates signature
  - Publishes to Kafka: customer-messages-inbound

POST /webhooks/twilio
  - Receives Twilio WhatsApp webhooks
  - Validates signature
  - Handles message bursts (8-12 sec merging)
  - Publishes to Kafka: customer-messages-inbound

POST /support/submit
  - Web form submission
  - Validates input (email format, message length)
  - Publishes to Kafka: customer-messages-inbound
  - Returns: ticket_id, estimated_response_time

GET /support/status/{ticket_id}
  - Returns ticket status and history
  - Public endpoint (no auth required)

GET /health
  - Liveness probe
  - Returns: status, version, uptime

GET /health/ready
  - Readiness probe
  - Checks: DB connection, Kafka connection
  - Returns: ready/not_ready
```

### 1.3 Kafka Event Schemas

**Output**: `specs/001-customer-success-fte/contracts/kafka-topics.yaml`

**Topics**:

```yaml
customer-messages-inbound:
  partitions: 10
  replication: 3
  schema:
    message_id: UUID
    customer_id: UUID (nullable, resolved by worker)
    channel: enum(email, whatsapp, web_form)
    content: string
    metadata:
      email: string (nullable)
      phone: string (nullable)
      subject: string (nullable)
      timestamp: ISO8601

agent-responses-outbound:
  partitions: 10
  replication: 3
  schema:
    ticket_id: string
    customer_id: UUID
    channel: enum(email, whatsapp, web_form)
    response_text: string
    escalated: boolean
    escalation_reason: string (nullable)

escalations:
  partitions: 5
  replication: 3
  schema:
    escalation_id: string
    ticket_id: string
    reason_code: enum(15 codes)
    urgency: enum(low, medium, high, urgent, critical)
    customer_context: object

metrics:
  partitions: 3
  replication: 3
  schema:
    metric_type: enum(response_time, sentiment, escalation, resolution)
    value: float
    labels: object
    timestamp: ISO8601
```

### 1.4 Quickstart Guide

**Output**: `specs/001-customer-success-fte/quickstart.md`

**Contents**:
1. Prerequisites (Docker, Kubernetes, uv, API keys)
2. Local development setup (docker-compose)
3. Database initialization (schema + seed data)
4. Running tests
5. Deploying to Kubernetes
6. Monitoring and debugging

---

## Phase 2: Implementation Roadmap

**Note**: Detailed tasks will be generated by `/sp.tasks` command. This section provides high-level implementation phases.

### Phase 2.1: Foundation (Hours 17-20)

**Database Layer**
- Create PostgreSQL schema with pgvector extension
- Implement connection pool with asyncpg
- Create database access layer (queries.py)
- Write migration scripts
- Seed knowledge base with product documentation

**Deliverables**:
- `production/database/schema.sql`
- `production/database/queries.py`
- `production/database/connection.py`
- `production/database/migrations/`

### Phase 2.2: Agent Core (Hours 21-24)

**CRITICAL PREREQUISITE**: Before implementing any OpenAI Agents SDK code, MUST fetch official documentation via Context7 MCP:
- Use Context7 MCP to retrieve OpenAI Agents SDK documentation
- Get latest API patterns, decorators, and best practices
- Verify tool integration patterns (@function_tool usage)
- Check async/await patterns and error handling
- **DO NOT implement based on assumptions** - always reference official docs from Context7

**OpenAI Agents SDK + LiteLLM Migration**
- Configure LiteLLM for multi-provider support (Groq, Anthropic, Ollama)
- Transform MCP tools → @function_tool with Pydantic validation (using patterns from Context7 docs)
- Extract system prompts from transition checklist
- Create agent orchestration logic with LiteLLM client
- Add error handling and retry logic (following OpenAI SDK patterns)
- Configure BGE-small-en-v1.5 for knowledge base embeddings

**Skill Integration** (skills already exist in `.claude/skills/`)
- Integrate with `sentiment-analysis` skill for real-time sentiment detection
- Integrate with `escalation-decision` skill for final escalation decisions
- Integrate with `channel-adaptation` skill for response formatting
- Integrate with `customer-identification` skill for cross-channel identity resolution
- Integrate with `knowledge-retrieval` skill for semantic search
- Agent invokes skills via Skill tool as needed during conversation processing

**Deliverables**:
- `production/agent/customer_success_agent.py`
- `production/agent/tools.py`
- `production/agent/prompts.py`
- `production/agent/skill_integrations.py` (skill invocation wrappers)
- `production/agent/formatters.py`

### Phase 2.3: API Layer (Hours 25-28)

**FastAPI Service**
- Implement webhook endpoints (Gmail, Twilio)
- Create web form submission endpoint
- Add health check endpoints
- Implement middleware (logging, error handling)
- Add request validation

**Deliverables**:
- `production/api/main.py`
- `production/api/routes/`
- `production/api/middleware.py`

### Phase 2.4: Event Streaming (Hours 29-31)

**Kafka Integration**
- Define topic schemas
- Implement producer for message publishing
- Create consumer base class
- Build message processor worker
- Add metrics collector worker

**Deliverables**:
- `production/kafka/topics.py`
- `production/kafka/producer.py`
- `production/kafka/consumer.py`
- `production/workers/message_processor.py`
- `production/workers/metrics_collector.py`

### Phase 2.5: Channel Integrations (Hours 32-36)

**Multi-Channel Handlers**
- Gmail API integration (receive + send)
- Twilio WhatsApp integration (webhook + send)
- Web form UI (HTML/CSS/JS)
- Channel-specific message parsing
- Response delivery logic

**Deliverables**:
- `production/channels/gmail_handler.py`
- `production/channels/whatsapp_handler.py`
- `production/channels/web_form_handler.py`
- `production/web_form/` (HTML/CSS/JS)

### Phase 2.6: Kubernetes Deployment (Hours 37-40)

**Container Orchestration**
- Create Dockerfile (multi-stage build)
- Write docker-compose.yml for local dev
- Create K8s manifests (deployments, services, statefulsets)
- Configure autoscaling (HPA)
- Set up monitoring and health checks

**Deliverables**:
- `production/Dockerfile`
- `production/docker-compose.yml`
- `production/k8s/` (all manifests)

### Phase 2.7: Testing & Validation (Hours 41-48)

**Comprehensive Testing**
- Unit tests for agent logic and tools
- Integration tests for channel handlers
- End-to-end tests for complete flows
- Load testing with locust
- 24-hour continuous operation test

**Deliverables**:
- `production/tests/` (all test files)
- Load test results documentation
- 24-hour test metrics report

---

## Key Architectural Decisions

### AD-1: Event-Driven Architecture with Kafka

**Decision**: Use Kafka for message queuing between intake and processing layers

**Rationale**:
- **Decoupling**: Webhook failures don't block message processing
- **Scalability**: Workers can scale independently of API pods
- **Reliability**: Messages persist in Kafka, enabling retry and replay
- **Ordering**: Partition by customer_id maintains conversation order
- **Observability**: All events flow through central pipeline

**Alternatives Considered**:
- Direct API → Agent calls: Rejected due to tight coupling, no retry mechanism
- Redis Streams: Rejected due to less mature ecosystem, weaker durability guarantees
- RabbitMQ: Rejected due to lower throughput, more complex clustering

**Trade-offs**:
- ✅ Pros: Reliability, scalability, observability
- ❌ Cons: Added complexity, operational overhead, eventual consistency

### AD-2: PostgreSQL + pgvector for Semantic Search

**Decision**: Use PostgreSQL with pgvector extension for knowledge base search

**Rationale**:
- **Unified Storage**: Single database for relational data + vector embeddings
- **ACID Guarantees**: Transactional consistency for customer data
- **Mature Ecosystem**: Well-understood operations, backup, monitoring
- **Cost-Effective**: No separate vector database license/hosting
- **Performance**: HNSW index provides <500ms search with 0.8 relevance threshold

**Alternatives Considered**:
- Pinecone/Weaviate: Rejected due to added cost, operational complexity
- Elasticsearch: Rejected due to heavier resource usage, less accurate semantic search
- In-memory search: Rejected due to scalability limits, no persistence

**Trade-offs**:
- ✅ Pros: Simplicity, cost, ACID guarantees
- ❌ Cons: Slightly slower than specialized vector DBs at massive scale

### AD-3: Stateless Agent Workers

**Decision**: Agent workers are stateless, all state in PostgreSQL

**Rationale**:
- **Horizontal Scaling**: Add/remove workers without coordination
- **Fault Tolerance**: Worker crashes don't lose conversation state
- **Deployment Flexibility**: Rolling updates without state migration
- **Load Balancing**: Kafka consumer groups distribute work automatically

**Alternatives Considered**:
- Stateful workers with local cache: Rejected due to complex state management
- Sticky sessions: Rejected due to uneven load distribution

**Trade-offs**:
- ✅ Pros: Scalability, reliability, simplicity
- ❌ Cons: Database load for every message (mitigated by connection pooling)

### AD-4: Smart Knowledge Base Search (2 attempts with threshold)

**Decision**: Max 2 KB searches with 0.8 relevance threshold on first attempt

**Rationale**:
- **Performance**: Skip unnecessary 2nd search when confidence is high (68% of cases)
- **Quality**: Low-confidence results trigger rephrased query
- **Cost Control**: Limit embedding API calls
- **Fail-Safe**: Escalate after 2 failed attempts (no infinite loops)

**Implementation**:
```python
# First search with original query
results = search_kb(query, threshold=0.8)
if results and max(r.score for r in results) >= 0.8:
    return results  # High confidence, done

# Second search with rephrased query
rephrased = rephrase_query(query, context)
results = search_kb(rephrased, threshold=0.7)
if results:
    return results

# No good results after 2 attempts
escalate(reason="no_information_found")
```

### AD-5: Cross-Channel Identity Resolution with Confidence Scoring

**Decision**: Link customers only on high-confidence matches (same email or verified phone)

**Rationale**:
- **Privacy**: Avoid false positives that leak customer data
- **GDPR Compliance**: Minimize data linking without explicit consent
- **Accuracy**: High confidence prevents wrong customer history being shown
- **Transparency**: Low-confidence matches prompt verification questions

**Confidence Levels**:
- **High (≥0.9)**: Same email (case-insensitive) or same verified phone → auto-link
- **Medium (0.7-0.89)**: Fuzzy name match + same domain → suggest link, ask verification
- **Low (<0.7)**: Don't link, treat as separate customer

---

## Risk Analysis & Mitigation

### R-1: Message Loss During Pod Restarts

**Risk**: Customer messages lost if pod crashes during processing

**Likelihood**: Medium | **Impact**: High (customer frustration, SLA breach)

**Mitigation**:
- Kafka consumer commits offset only after successful processing
- Graceful shutdown (SIGTERM handler) completes in-flight messages
- PodDisruptionBudget ensures minimum replicas during rolling updates
- Dead letter queue for messages that fail after 3 retries

**Validation**: Chaos testing with random pod kills every 2 hours

### R-2: Gmail API Rate Limits

**Risk**: Gmail API quota exceeded during high-volume periods

**Likelihood**: Medium | **Impact**: Medium (delayed responses)

**Mitigation**:
- Implement exponential backoff with jitter
- Monitor quota usage via metrics
- Queue messages in Kafka when rate limited
- Alert on approaching quota limits (80% threshold)

**Validation**: Load test with 200+ emails/minute

### R-3: Knowledge Base Search Latency

**Risk**: Semantic search exceeds 500ms target, degrading user experience

**Likelihood**: Low | **Impact**: Medium (slower responses)

**Mitigation**:
- Use HNSW index (faster than IVFFlat)
- Cache frequent queries in Redis (optional optimization)
- Monitor p95 latency, alert on >400ms
- Fallback to keyword search if vector search times out

**Validation**: Load test with 100 concurrent searches

### R-4: Cross-Channel Identity Conflicts

**Risk**: Same customer creates multiple accounts, conversation history fragmented

**Likelihood**: Medium | **Impact**: Low (suboptimal UX, not critical)

**Mitigation**:
- Fuzzy matching suggests potential duplicates
- Manual merge tool for support team (future enhancement)
- Log low-confidence matches for analysis
- Prompt customer for verification when uncertain

**Validation**: Test with sample tickets containing name variations

### R-5: Escalation Rule False Negatives

**Risk**: Restricted topic not escalated, AI provides wrong answer

**Likelihood**: Low | **Impact**: Critical (compliance, customer trust)

**Mitigation**:
- Comprehensive keyword list from 51 sample tickets
- Word-boundary regex to avoid false positives
- Multiple escalation triggers (keywords + sentiment + KB miss)
- Regular audit of escalated vs auto-resolved tickets
- Human review of edge cases

**Validation**: Test suite with 100+ escalation scenarios

---

## Success Criteria Mapping

Mapping spec.md success criteria to implementation validation:

| Success Criterion | Implementation Validation | Test Method |
|-------------------|---------------------------|-------------|
| SC-001: <3s processing | Agent processing time metric | Load test, p95 latency |
| SC-002: 85% accuracy | Test set evaluation | 100+ sample tickets |
| SC-003: <20% escalation | Escalation rate metric | 24-hour test analysis |
| SC-004: 95% cross-channel ID | Identity resolution accuracy | Cross-channel test cases |
| SC-005: 99.9% uptime | Availability metric | 24-hour chaos test |
| SC-006: 100+ concurrent | Throughput under load | Locust load test |
| SC-007: 90% relevant docs | KB search relevance | Manual evaluation |
| SC-008: Avg sentiment >0.6 | Sentiment tracking | 24-hour test analysis |
| SC-009: 100% escalation accuracy | Escalation test suite | Restricted topic tests |
| SC-010: 100% format compliance | Response validation | Channel-specific tests |
| SC-011: <30s end-to-end | E2E latency metric | Integration tests |
| SC-012: 100% email formatting | Email template validation | Email test suite |
| SC-013: 80% WhatsApp <300 chars | Response length metric | WhatsApp test suite |
| SC-014: No message loss | Message delivery guarantee | Chaos testing |
| SC-015: Daily reports generated | Metrics aggregation | Automated report test |

---

## Next Steps

**After `/sp.plan` completion**:

1. **Review & Approve Plan**: Stakeholder review of architectural decisions
2. **Run `/sp.tasks`**: Generate detailed, dependency-ordered task list
3. **Begin Implementation**: Start with Phase 2.1 (Database Foundation)
4. **Iterative Development**: Follow TDD cycle (Red → Green → Refactor)
5. **Continuous Testing**: Run test suite after each phase
6. **Deploy to K8s**: Incremental deployment with health checks
7. **24-Hour Validation**: Final acceptance test before production

**Estimated Timeline**: 48-72 development hours (per hackathon requirements)

---

**Plan Status**: ✅ COMPLETE - Ready for `/sp.tasks` command

**Branch**: `001-customer-success-fte`
**Spec**: [spec.md](./spec.md)
**Transition Checklist**: [transition-checklist.md](./transition-checklist.md)
**Next Command**: `/sp.tasks` to generate implementation tasks
