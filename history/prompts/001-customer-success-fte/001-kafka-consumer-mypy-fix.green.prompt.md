---
id: "001"
title: "Fix Kafka Consumer Mypy Type Error"
stage: green
date: "2026-03-05"
surface: agent
model: claude-sonnet-4-6
feature: "001-customer-success-fte"
branch: 001-customer-success-fte
user: syedhuzaifa
command: "fix consumer.py mypy arg-type error"
labels: ["kafka", "mypy", "type-safety", "consumer", "bug-fix"]
links:
  spec: "null"
  ticket: "null"
  adr: "null"
  pr: "null"
files:
  - production/kafka/consumer.py
tests:
  - "null"
---

## Prompt

Argument 1 to 'process_message' of 'BaseConsumer' has incompatible type 'dict[Any, Any] | None'; expected 'dict[Any, Any]' Mypy arg-type No quick fixes available

## Response

Fixed the Mypy `arg-type` error in `production/kafka/consumer.py` by introducing a module-level `_deserialize(data: bytes) -> Optional[dict]` helper function. This helper returns `None` on bad UTF-8, invalid JSON, or non-object JSON — never raises.

In the `run()` loop, replaced the inline `try/except` deserialization block with:
1. `payload: Optional[dict] = _deserialize(raw_msg.value)`
2. `if payload is None: ... continue` — allows Mypy to narrow the type
3. After the None check, `payload` is definitively `dict` at the `process_message(payload, ...)` call site

This satisfies Mypy's type narrowing rules and also improves code clarity and reusability of the deserialization logic.

## Outcome

- Mypy `arg-type` error resolved
- Consumer loop now handles: tombstone messages (None value guard), deserialization errors, and `asyncio.CancelledError` propagation correctly
- `_started` flag prevents calling `stop()` on an unstarted consumer
- Abstract method `process_message` has complete docstring and `...` body
