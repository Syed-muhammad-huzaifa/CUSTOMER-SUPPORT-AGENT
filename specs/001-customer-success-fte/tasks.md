# Tasks: Customer Success FTE

**Feature**: Customer Success FTE
**Branch**: `001-customer-success-fte`
**Input**: Design documents from `/specs/001-customer-success-fte/`
**Prerequisites**: plan.md, spec.md, data-model.md, research.md, contracts/, quickstart.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `- [ ] [ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3, US4, US5)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Create production/ directory structure per plan.md (agent/, channels/, workers/, api/, database/, kafka/, tests/, k8s/)
- [x] T002 Initialize Python project with uv in production/ directory
- [x] T003 [P] Create pyproject.toml with dependencies: litellm, sentence-transformers, fastapi, asyncpg, aiokafka, pydantic, httpx, pytest
- [x] T004 [P] Create .env.example file with all required environment variables (LLM_MODEL, GROQ_API_KEY, EMBEDDING_MODEL, DATABASE_URL, KAFKA_BOOTSTRAP_SERVERS, etc.)
- [x] T005 [P] Create docker-compose.yml for local development (PostgreSQL 16 + pgvector, Kafka, Zookeeper, Redis)
- [x] T006 [P] Create .gitignore for Python project (venv/, __pycache__/, .env, *.pyc, .pytest_cache/)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Database Foundation

- [x] T007 Create production/database/schema.sql with official hackathon schema (customers, customer_identifiers, conversations, messages, tickets, knowledge_base, channel_configs, agent_metrics)
- [x] T008 Create production/database/migrations/001_initial_schema.sql with CREATE TABLE statements
- [x] T009 Create production/database/migrations/002_add_indexes.sql with all indexes from data-model.md
- [x] T010 Create production/database/migrations/003_add_pgvector.sql with HNSW index for knowledge_base.embedding (384 dimensions)
- [x] T011 Create production/database/connection.py with asyncpg connection pool management
- [x] T012 Create production/database/queries.py with async database access functions (create_customer, create_ticket, create_conversation, create_message, search_knowledge_base)

### Embedding & Knowledge Base

- [x] T013 Create production/embeddings/bge_embeddings.py to initialize BGE-small-en-v1.5 model with sentence-transformers
- [x] T014 Create production/scripts/seed_knowledge_base.py to generate embeddings and populate knowledge_base table from context/product-docs.md
- [ ] T015 Test BGE-small-en-v1.5 embedding generation (verify 384 dimensions output)
- [ ] T016 Test semantic search query with pgvector HNSW index (verify <500ms latency)

### Kafka Infrastructure

- [x] T017 Create production/kafka/topics.py with topic definitions (customer-messages-inbound, agent-responses-outbound, escalations, metrics)
- [x] T018 Create production/kafka/producer.py with async Kafka producer using aiokafka
- [x] T019 Create production/kafka/consumer.py with async Kafka consumer using aiokafka
- [x] T020 Create production/kafka/schemas.py with Pydantic models for all event schemas from contracts/kafka-topics.yaml

### Agent Core - OpenAI Agents SDK + LiteLLM

**⚠️ CRITICAL**: Before implementing, fetch OpenAI Agents SDK documentation via Context7 MCP

- [x] T021 **Use Context7 MCP to fetch OpenAI Agents SDK official documentation** (agent initialization, @function_tool patterns, async/await, error handling)
- [x] T022 Create production/agent/prompts.py with system prompts extracted from transition-checklist.md
- [x] T023 Create production/agent/skill_integrations.py with wrappers to invoke skills from .claude/skills/ (sentiment-analysis, escalation-decision, channel-adaptation, customer-identification, knowledge-retrieval)
- [x] T024 Create production/agent/tools.py with @function_tool decorated functions (search_knowledge_base, create_ticket, get_customer_history, check_escalation_rules) using patterns from Context7 docs
- [x] T025 Create production/agent/customer_success_agent.py with OpenAI Agents SDK agent initialization using LiteLLM (model=groq/llama-3.1-70b-versatile)
- [x] T026 Configure LiteLLM in production/agent/llm_config.py for multi-provider support (Groq, Anthropic, Ollama fallbacks)
- [ ] T027 Test agent initialization with LiteLLM and verify tool invocation works

### API Foundation

- [x] T028 Create production/api/main.py with FastAPI application initialization
- [x] T029 Create production/api/middleware.py with logging, error handling, and CORS middleware
- [x] T030 Create production/api/routes/health.py with /health and /health/ready endpoints
- [ ] T031 Test health check endpoints return correct status

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Customer Receives Help via Web Form (Priority: P1) 🎯 MVP

**Goal**: Customer submits web form with question and receives immediate, helpful response with ticket ID

**Independent Test**: Submit web form with product question, verify relevant response returned within 30 seconds with ticket ID

### Implementation for User Story 1

- [x] T032 [P] [US1] Create production/api/routes/web_form.py with POST /support/submit endpoint
- [x] T033 [P] [US1] Create production/api/schemas/web_form.py with Pydantic models for SupportFormSubmission and SupportFormResponse
- [x] T034 [US1] Implement web form handler in production/channels/web_form_handler.py (validate input, create customer if new, create conversation, create ticket, publish to Kafka)
- [x] T035 [US1] Create production/workers/message_processor.py with Kafka consumer for customer-messages-inbound topic
- [x] T036 [US1] Implement message processing logic: consume message → invoke agent → invoke knowledge-retrieval skill → invoke channel-adaptation skill → publish response to agent-responses-outbound
- [x] T037 [US1] Implement response delivery for web form in production/channels/web_form_handler.py (consume agent-responses-outbound, return to API)
- [x] T038 [US1] Add validation for web form inputs (email format, message length 10-5000 chars)
- [x] T039 [US1] Add error handling for empty/short messages (prompt for more details)
- [ ] T040 [US1] Test end-to-end: submit web form → receive response with ticket ID within 30 seconds

**Checkpoint**: User Story 1 complete - web form channel fully functional

---

## Phase 4: User Story 2 - Customer Contacts via Email (Priority: P2)

**Goal**: Customer emails support address, system reads email, searches knowledge base, replies with formal email including greeting and signature

**Independent Test**: Send email to support address, verify formal email response received within 30 seconds

### Implementation for User Story 2

- [x] T041 [P] [US2] Create production/api/routes/webhooks.py with POST /webhooks/gmail endpoint
- [x] T042 [P] [US2] Create production/channels/gmail_handler.py with Gmail API + Pub/Sub webhook handler
- [ ] T043 [US2] Implement Gmail webhook validation (verify Pub/Sub signature)
- [ ] T044 [US2] Implement Gmail message fetching using Gmail API (decode base64, extract sender, subject, body)
- [ ] T045 [US2] Implement customer identification for email (check customers.email, create if new, link via customer_identifiers)
- [ ] T046 [US2] Create conversation and ticket for email channel, publish to customer-messages-inbound
- [ ] T047 [US2] Invoke channel-adaptation skill with channel=email to format response (formal tone, greeting, signature)
- [ ] T048 [US2] Implement Gmail reply sending using Gmail API (proper threading with In-Reply-To header)
- [ ] T049 [US2] Invoke sentiment-analysis skill on email content, check for negative sentiment (<0.3)
- [ ] T050 [US2] Invoke escalation-decision skill if sentiment <0.3 or refund/pricing keywords detected
- [ ] T051 [US2] If escalated, publish to escalations topic and send brief acknowledgment email
- [ ] T052 [US2] Test end-to-end: send email → receive formal reply with greeting/signature within 30 seconds
- [ ] T053 [US2] Test escalation: send angry email → verify escalation and acknowledgment

**Checkpoint**: User Story 2 complete - email channel fully functional

---

## Phase 5: User Story 3 - Customer Contacts via WhatsApp (Priority: P2)

**Goal**: Customer sends WhatsApp message, system responds with concise, conversational answer under 300 characters

**Independent Test**: Send WhatsApp message, verify concise casual response received within 30 seconds

### Implementation for User Story 3

- [x] T054 [P] [US3] Create production/api/routes/webhooks.py with POST /webhooks/twilio endpoint (if not exists from US2)
- [x] T055 [P] [US3] Create production/channels/whatsapp_handler.py with Twilio WhatsApp webhook handler
- [ ] T056 [US3] Implement Twilio webhook validation (verify X-Twilio-Signature)
- [ ] T057 [US3] Implement WhatsApp message parsing (extract From phone, Body, MessageSid, ProfileName)
- [ ] T058 [US3] Implement customer identification for WhatsApp (check customers.phone in E.164 format, create if new, link via customer_identifiers)
- [ ] T059 [US3] Create conversation and ticket for whatsapp channel, publish to customer-messages-inbound
- [ ] T060 [US3] Invoke channel-adaptation skill with channel=whatsapp to format response (casual tone, <300 chars preferred)
- [ ] T061 [US3] Implement message splitting logic if response >300 chars (split with indicators 1/2, 2/2)
- [ ] T062 [US3] Implement WhatsApp reply sending using Twilio API
- [ ] T063 [US3] Handle message bursts (merge messages received within 8-12 seconds from same customer)
- [ ] T064 [US3] Invoke escalation-decision skill if explicit human request detected ("human", "agent", "representative")
- [ ] T065 [US3] Test end-to-end: send WhatsApp message → receive concise response <300 chars within 30 seconds
- [ ] T066 [US3] Test message splitting: send complex question → verify response split with indicators
- [ ] T067 [US3] Test explicit escalation: send "I want to talk to a human" → verify immediate escalation

**Checkpoint**: User Story 3 complete - WhatsApp channel fully functional

---

## Phase 6: User Story 4 - Cross-Channel Conversation Continuity (Priority: P3)

**Goal**: Customer who previously contacted via email now sends WhatsApp message, system recognizes them and retrieves conversation history

**Independent Test**: Customer contacts via email, then WhatsApp, verify system references previous conversation

### Implementation for User Story 4

- [ ] T068 [P] [US4] Invoke customer-identification skill to unify customer identity across channels (fuzzy matching on name, email domain, phone)
- [ ] T069 [US4] Implement cross-channel customer lookup in production/database/queries.py (search customer_identifiers by email and phone)
- [ ] T070 [US4] Implement confidence scoring for identity matches (≥0.9 auto-link, 0.7-0.89 verify, <0.7 separate)
- [ ] T071 [US4] Implement conversation history retrieval in production/database/queries.py (get all conversations for customer_id across channels)
- [ ] T072 [US4] Update agent context with conversation history when processing messages from returning customers
- [ ] T073 [US4] Implement conversation linking logic (link new conversation to existing ticket if same issue)
- [ ] T074 [US4] Test cross-channel identification: email → WhatsApp with same customer, verify history retrieved
- [ ] T075 [US4] Test conversation linking: web form → email about same issue, verify ticket updated
- [ ] T076 [US4] Test separate threads: customer contacts about different issues, verify separate conversations maintained

**Checkpoint**: User Story 4 complete - cross-channel continuity working

---

## Phase 7: User Story 5 - Daily Sentiment and Performance Reporting (Priority: P3)

**Goal**: Support managers receive automated daily reports with sentiment trends, escalation rates, response times, and common topics

**Independent Test**: Run system for 24 hours, verify comprehensive report generated with accurate metrics

### Implementation for User Story 5

- [x] T077 [P] [US5] Create production/workers/metrics_collector.py with Kafka consumer for metrics topic
- [x] T078 [P] [US5] Implement metrics aggregation logic (consume metrics events, aggregate by channel, time window)
- [x] T079 [US5] Create production/reporting/daily_report.py with report generation logic
- [ ] T080 [US5] Implement sentiment trend analysis (calculate average sentiment by day, detect declining trends)
- [ ] T081 [US5] Implement escalation rate calculation (escalations / total tickets by channel)
- [ ] T082 [US5] Implement response time analysis (p50, p95, p99 latency by channel)
- [ ] T083 [US5] Implement topic extraction and trending analysis (identify common keywords/topics from conversations)
- [ ] T084 [US5] Create report template with all required metrics (sentiment, escalation rate, response time, trending topics)
- [ ] T085 [US5] Implement scheduled report generation (daily at 8 AM using cron or K8s CronJob)
- [ ] T086 [US5] Implement report delivery (email to support managers or save to S3/file system)
- [ ] T087 [US5] Test report generation with sample data (verify all metrics calculated correctly)
- [ ] T088 [US5] Test 24-hour validation: run system, generate report, verify accuracy

**Checkpoint**: User Story 5 complete - daily reporting functional

---

## Phase 8: Kubernetes Deployment & Production Readiness

**Purpose**: Deploy to Kubernetes with autoscaling, monitoring, and production configuration

- [x] T089 [P] Create Dockerfile for production image (multi-stage build with uv, Python 3.11+)
- [x] T090 [P] Create production/k8s/namespace.yaml for customer-success namespace
- [x] T091 [P] Create production/k8s/configmap.yaml with non-sensitive configuration
- [x] T092 [P] Create production/k8s/secrets.yaml template for sensitive data (API keys, database credentials)
- [x] T093 [P] Create production/k8s/postgres-statefulset.yaml for PostgreSQL with pgvector
- [x] T094 [P] Create production/k8s/kafka-deployment.yaml for Kafka and Zookeeper
- [x] T095 [P] Create production/k8s/api-deployment.yaml for FastAPI pods (3 replicas)
- [x] T096 [P] Create production/k8s/worker-deployment.yaml for message processor pods (5 replicas)
- [x] T097 [P] Create production/k8s/api-service.yaml with LoadBalancer for API access
- [x] T098 [P] Create production/k8s/ingress.yaml for external access
- [x] T099 [P] Create production/k8s/hpa.yaml for horizontal pod autoscaling (CPU/memory based)
- [x] T100 [P] Create production/k8s/pdb.yaml for pod disruption budgets (ensure availability during updates)
- [ ] T101 Test local Kubernetes deployment with minikube
- [ ] T102 Test pod autoscaling under load (scale from 5 to 20 workers)
- [ ] T103 Test graceful shutdown (SIGTERM handling, Kafka offset commit)
- [ ] T104 Test pod restart resilience (no message loss during restarts)

---

## Phase 9: Testing & Validation

**Purpose**: Comprehensive testing to validate all success criteria

### Integration Tests

- [x] T105 [P] Create tests/integration/test_web_form_flow.py (submit form → verify response with ticket ID)
- [ ] T106 [P] Create tests/integration/test_email_flow.py (send email → verify formal reply)
- [ ] T107 [P] Create tests/integration/test_whatsapp_flow.py (send WhatsApp → verify concise reply)
- [ ] T108 [P] Create tests/integration/test_cross_channel.py (email → WhatsApp → verify history)
- [x] T109 [P] Create tests/integration/test_escalation.py (pricing question → verify escalation)
- [x] T110 [P] Create tests/integration/test_sentiment.py (angry message → verify escalation)

### Load & Performance Tests

- [ ] T111 Create tests/load_test.py using locust (100 concurrent users, 5 minute test)
- [ ] T112 Run load test and verify p95 latency <3 seconds
- [ ] T113 Run load test and verify no errors under 100 concurrent users
- [ ] T114 Test knowledge base search latency (verify <500ms for semantic search)

### 24-Hour Validation Test

- [ ] T115 Create tests/24hour_test.py with continuous load (web form: 100/min, email: 50/min, WhatsApp: 50/min)
- [ ] T116 Implement chaos testing (random pod kills every 2 hours)
- [ ] T117 Run 24-hour test and verify 99.9% uptime (< 1.44 minutes downtime)
- [ ] T118 Run 24-hour test and verify no message loss during pod restarts
- [ ] T119 Generate validation report with all success criteria metrics

### Success Criteria Validation

- [ ] T120 Validate SC-001: Response time <3 seconds (p95 latency from load test)
- [ ] T121 Validate SC-002: 85% accuracy on 100+ test questions
- [ ] T122 Validate SC-003: Escalation rate <20% (from 24-hour test)
- [ ] T123 Validate SC-004: Cross-channel ID accuracy >95% (from integration tests)
- [ ] T124 Validate SC-005: 99.9% uptime (from 24-hour test)
- [ ] T125 Validate SC-006: 100+ concurrent users (from load test)
- [ ] T126 Validate SC-007: 90% relevant docs (manual evaluation of 100 responses)
- [ ] T127 Validate SC-008: Average sentiment >0.6 (from 24-hour test)
- [ ] T128 Validate SC-009: 100% escalation accuracy for pricing/refund/legal (from integration tests)
- [ ] T129 Validate SC-010: 100% format compliance (email formal, WhatsApp casual, web semi-formal)
- [ ] T130 Validate SC-011: Web form <30s end-to-end (from integration tests)
- [ ] T131 Validate SC-012: 100% email greeting/signature (from integration tests)
- [ ] T132 Validate SC-013: 80% WhatsApp <300 chars (from 24-hour test)
- [ ] T133 Validate SC-014: No message loss during restarts (from chaos testing)
- [ ] T134 Validate SC-015: Daily reports generated (from 24-hour test)

---

## Phase 10: Polish & Documentation

**Purpose**: Final polish, documentation, and production readiness

- [ ] T135 [P] Update production/README.md with setup instructions, architecture overview, deployment guide
- [ ] T136 [P] Create production/docs/API.md with API endpoint documentation
- [ ] T137 [P] Create production/docs/DEPLOYMENT.md with Kubernetes deployment guide
- [ ] T138 [P] Create production/docs/MONITORING.md with monitoring and alerting setup
- [ ] T139 [P] Create production/docs/TROUBLESHOOTING.md with common issues and solutions
- [ ] T140 [P] Add logging for all critical operations (agent invocations, escalations, errors)
- [ ] T141 [P] Add metrics collection for Prometheus (response time, escalation rate, sentiment)
- [ ] T142 [P] Configure Grafana dashboards for monitoring
- [ ] T143 Test all documentation by following setup instructions on clean environment
- [ ] T144 Final code review and cleanup (remove debug code, optimize imports)
- [ ] T145 Create production deployment checklist

---

## Dependencies & Parallel Execution

### User Story Dependencies

```
Phase 1 (Setup) → Phase 2 (Foundation) → Phase 3-7 (User Stories in parallel)
                                       ↓
                                    Phase 8 (K8s Deployment)
                                       ↓
                                    Phase 9 (Testing)
                                       ↓
                                    Phase 10 (Polish)
```

**User Stories can be implemented in parallel after Phase 2**:
- US1 (Web Form) - No dependencies, can start immediately
- US2 (Email) - No dependencies, can start immediately
- US3 (WhatsApp) - No dependencies, can start immediately
- US4 (Cross-Channel) - Depends on US1, US2, US3 being complete
- US5 (Reporting) - Can start anytime, depends on metrics being collected

### Parallel Execution Examples

**After Phase 2 completes, these can run in parallel**:
- Team A: US1 (T032-T040) - Web Form implementation
- Team B: US2 (T041-T053) - Email implementation
- Team C: US3 (T054-T067) - WhatsApp implementation

**After US1, US2, US3 complete**:
- Team A: US4 (T068-T076) - Cross-channel continuity
- Team B: US5 (T077-T088) - Reporting
- Team C: Phase 8 (T089-T104) - Kubernetes deployment

---

## Implementation Strategy

### MVP Scope (Minimum Viable Product)

**Recommended MVP**: User Story 1 only (Web Form)
- Demonstrates core agent capabilities
- Fully testable independently
- Provides immediate value
- Foundation for other channels

**MVP Tasks**: T001-T031 (Setup + Foundation) + T032-T040 (US1)
**Estimated Time**: 24-32 hours

### Incremental Delivery

1. **Week 1**: MVP (US1 - Web Form)
2. **Week 2**: US2 (Email) + US3 (WhatsApp)
3. **Week 3**: US4 (Cross-Channel) + US5 (Reporting)
4. **Week 4**: K8s Deployment + Testing + Polish

---

## Task Summary

- **Total Tasks**: 145
- **Setup**: 6 tasks (T001-T006)
- **Foundation**: 25 tasks (T007-T031)
- **User Story 1**: 9 tasks (T032-T040)
- **User Story 2**: 13 tasks (T041-T053)
- **User Story 3**: 14 tasks (T054-T067)
- **User Story 4**: 9 tasks (T068-T076)
- **User Story 5**: 12 tasks (T077-T088)
- **Kubernetes**: 16 tasks (T089-T104)
- **Testing**: 30 tasks (T105-T134)
- **Polish**: 11 tasks (T135-T145)

**Parallel Opportunities**: 45 tasks marked with [P] can run in parallel

---

**Status**: ✅ READY FOR IMPLEMENTATION
**Next Step**: Begin Phase 1 (Setup) tasks
**Estimated Total Time**: 48-72 development hours
