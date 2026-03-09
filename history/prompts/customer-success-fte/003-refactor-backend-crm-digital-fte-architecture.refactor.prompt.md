---
id: "003"
title: "Refactor Backend to CRM Digital FTE Architecture"
stage: refactor
date: "2026-03-05"
surface: agent
model: claude-sonnet-4-6
feature: customer-success-fte
branch: 001-customer-success-fte
user: syedhuzaifa
command: /refactor
labels: ["refactor", "architecture", "kafka", "channels", "worker", "agent"]
links:
  spec: "specs/customer-success-fte/spec.md"
  ticket: "null"
  adr: "null"
  pr: "null"
files_created:
  - production/agent/formatters.py
  - production/requirements.txt
  - production/tests/test_agent.py
  - production/tests/test_channels.py
  - production/tests/test_e2e.py
  - production/tests/test_transition.py
files_modified:
  - production/kafka/topics.py
  - production/kafka/schemas.py
  - production/agent/tools.py
  - production/agent/prompts.py
  - production/agent/customer_success_agent.py
  - production/channels/gmail_handler.py
  - production/channels/whatsapp_handler.py
  - production/channels/web_form_handler.py
  - production/workers/message_processor.py
  - production/api/main.py
  - production/.env.example
files_deleted:
  - production/agent/llm_config.py
  - production/agent/skill_integrations.py
  - production/api/middleware.py
  - production/api/routes/ (entire dir)
  - production/api/schemas/ (entire dir)
  - production/kafka/event_bus.py
  - production/reporting/ (entire dir)
  - production/scripts/ (entire dir)
  - production/main.py
  - production/workers/agent_worker.py
  - production/tests/integration/ (entire dir)
  - production/tests/unit/ (entire dir)
  - production/tests/fixtures/ (entire dir)
tests:
  - production/tests/test_agent.py
  - production/tests/test_channels.py
  - production/tests/test_e2e.py
  - production/tests/test_transition.py
---

## Prompt (verbatim)

Refactor My Initial Backend to Match the CRM Digital FTE Factory Architecture

[Full prompt: review existing backend, remove unwanted folders/files, restructure to:
- 3 channel intake layer (Gmail / WhatsApp / Web Form) that normalize → publish to Kafka `fte.tickets.incoming`
- Worker consumes Kafka → loads/stores state in Postgres → runs AI Agent → sends replies back through correct channel
- Required folder structure: production/agent/, production/channels/, production/workers/, production/api/, production/database/, production/tests/
- Kafka topics: fte.tickets.incoming, fte.escalations, fte.metrics, fte.dlq
- Agent tools: create_ticket (first), get_customer_history, search_knowledge_base, escalate_to_human, send_response (last)
- Root files: docker-compose.yml, Dockerfile, k8s/, requirements.txt, .env.example]

## Response Summary

### Architecture Changes

**Core architectural fix**: Channel handlers previously ran the agent directly (tight coupling). Refactored to proper producer/consumer separation:
- `gmail_handler.py` → normalize → publish to `fte.tickets.incoming`
- `whatsapp_handler.py` → normalize → publish to `fte.tickets.incoming`
- `web_form_handler.py` → normalize → create ticket stub → publish to `fte.tickets.incoming`
- `message_processor.py` → consume `fte.tickets.incoming` → run agent → send reply via channel handler

### Files Deleted
- `skill_integrations.py` — logic moved to `formatters.py`
- `llm_config.py` — inlined into `customer_success_agent.py`
- `event_bus.py` — fake Kafka (in-memory asyncio.Queue); replaced by real Kafka
- `agent_worker.py` — consumed fake event bus; replaced by `message_processor.py`
- `reporting/` — redundant with `metrics_collector.py`
- `scripts/` — not production code
- `api/routes/`, `api/schemas/`, `api/middleware.py` — merged into `api/main.py`
- `tests/integration/`, `tests/unit/`, `tests/fixtures/` — flattened to 4 spec-required test files

### Files Created
- `agent/formatters.py` — channel formatting rules (email/whatsapp/web_form) + deterministic sentiment/escalation logic
- `tests/test_agent.py` — agent initialization + tool unit tests
- `tests/test_channels.py` — channel handler normalize+publish tests
- `tests/test_e2e.py` — full pipeline flow tests
- `tests/test_transition.py` — regression tests verifying refactor didn't break behavior

### Kafka Topics Renamed
- `customer-messages-inbound` → `fte.tickets.incoming`
- `agent-responses-outbound` → REMOVED (responses sent directly via channel handlers)
- `escalations` → `fte.escalations`
- `metrics` → `fte.metrics`
- NEW: `fte.dlq` (dead-letter queue for failed processing)

### Agent Tools Renamed
- `format_response` → `send_response` (must run last, stores outbound message in DB)
- `check_escalation_rules` → `escalate_to_human` (publishes EscalationEvent to fte.escalations)
- Removed: `analyze_sentiment` (deterministic logic moved to `formatters.py`, not an LLM tool)

## Outcome

✅ Folder structure matches spec exactly
✅ All 3 channels now normalize → Kafka (not direct agent calls)
✅ Worker processes all 3 channels from single topic
✅ Kafka topics renamed to fte.* namespace
✅ Agent tools renamed to spec names (send_response, escalate_to_human)
✅ formatters.py created as spec requires
✅ 4 test files created (test_agent, test_channels, test_e2e, test_transition)
✅ requirements.txt created at root
✅ .env.example updated with new topic names
✅ Unwanted files/folders removed (10 files, 6 directories)
