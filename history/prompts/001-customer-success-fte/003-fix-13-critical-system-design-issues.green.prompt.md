---
id: "003"
title: "Fix 13 Critical System Design Issues"
stage: green
date: "2026-03-10"
surface: agent
model: claude-sonnet-4-6
feature: "001-customer-success-fte"
branch: "001-customer-success-fte"
user: syedhuzaifa
command: "fix all the things as a expert system designer and backend developer just left point 13 and rest of the 13 fix it 1 to 12 and 14 now do the work"
labels: ["backend", "system-design", "bug-fix", "kafka", "agent", "database", "channels"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - "production/backend/kafka/schemas.py"
  - "production/backend/channels/web_form_handler.py"
  - "production/backend/channels/gmail_handler.py"
  - "production/backend/channels/whatsapp_handler.py"
  - "production/backend/workers/message_processor.py"
  - "production/backend/workers/dlq_consumer.py"
  - "production/backend/agent/customer_success_agent.py"
  - "production/backend/database/queries.py"
  - "production/backend/database/seed_knowledge_base.py"
  - "production/backend/database/schema.sql"
  - "production/backend/api/main.py"
tests: []
---

## Prompt

fix all the things as a expert system designer and backend developer just left point 13 and rest of the 13 fix it 1 to 12 and 14 now do the work

## Response

Implemented all 13 critical system design fixes:

**Fix 1** — Double inbound message write: Removed `db.create_message()` from `web_form_handler.py`. Message is now written only by `message_processor.py` (single source of truth).

**Fix 2** — Empty ticket_id in pre-escalation EscalationEvent: Added Step 2b in `message_processor.py` to get-or-create a ticket stub before the pre-escalation check. EscalationEvent now uses the real `ticket_id`.

**Fix 3** — No timeout on `Runner.run()`: Wrapped `Runner.run()` with `asyncio.wait_for(..., timeout=90.0)` in `customer_success_agent.py`. Raises RuntimeError on timeout which triggers the DLQ path.

**Fix 4** — WhatsApp burst buffer message loss on shutdown: Added `flush_burst_buffer()` to `whatsapp_handler.py`. Called from `message_processor.py` shutdown sequence before stopping the Kafka consumer.

**Fix 5** — No DLQ consumer: Created `workers/dlq_consumer.py` with `DLQConsumer` class. Logs DLQ events, tracks failure counts per message, emits critical alerts after MAX_RETRIES_BEFORE_ALERT=3, publishes metrics.

**Fix 6** — No message length validation: Added `content = content[:8000]` in `message_processor.py` before agent call to prevent token overflow.

**Fix 7** — No Gmail webhook authentication: Added `PUBSUB_VERIFICATION_TOKEN` check in `/webhooks/gmail` route in `api/main.py`. Returns 401 if token mismatch.

**Fix 8** — Gmail `send_reply()` silently fails: Added 3-attempt retry loop with exponential backoff (1s, 2s) in `gmail_handler.py`.

**Fix 9** — Conversations never expire: Added `expire_stale_conversations(hours=72)` to `database/queries.py`. Called from worker startup in `main()`.

**Fix 10** — Web form conversation_id not in Kafka metadata: Added `conversation_id` field to `InboundMessageMetadata` schema. `web_form_handler.py` now passes it. `message_processor.py` uses it to look up the pre-created conversation instead of creating a new one.

**Fix 11** — `channel_configs` dead code: Added comments in `schema.sql` marking the table as reserved for future use.

**Fix 12** — Empty agent response not validated: Added check after agent call — if response is empty, falls back to apology + sets `is_escalated=True`.

**Fix 14** — Manual KB seeding: Added `auto_seed_if_empty()` to `seed_knowledge_base.py`. Non-interactive, skips if already seeded. Called from `message_processor.py` startup.
