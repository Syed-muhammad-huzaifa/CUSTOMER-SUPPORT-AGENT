---
id: 002
title: Switch OpenAI Fix Bugs Integrate Skills
stage: green
date: 2026-03-09
surface: agent
model: claude-sonnet-4-6
feature: 001-customer-success-fte
branch: 001-customer-success-fte
user: syedhuzaifa
command: fix agent/ and workers/message_processor.py — switch Gemini→OpenAI, fix duplicate messages, double footer, double greeting/signature, integrate skills
labels: ["openai", "bug-fix", "skills", "channel-adaptation", "sentiment-analysis", "escalation-decision", "knowledge-retrieval", "customer-identification"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - production/backend/agent/customer_success_agent.py
  - production/backend/agent/tools.py
  - production/backend/agent/prompts.py
  - production/backend/agent/formatters.py
  - production/backend/workers/message_processor.py
tests:
  - none
---

## Prompt

Fix the following files in /home/syedhuzaifa/hackathon-5/production/backend/agent/ and /home/syedhuzaifa/hackathon-5/production/backend/workers/message_processor.py

The issues to fix:
1. Switch from Gemini to OpenAI (OPENAI_KEY env var, model gpt-4o-mini)
2. Double "Need more help?" footer - APOLOGY_RESPONSES web_form already has it, formatter adds another
3. send_response tool saves to DB AND processor also saves = duplicate messages
4. Agent writes greeting+signature AND formatter adds its own = double greeting/signature
5. Integrate skills: channel-adaptation, customer-identification, escalation-decision, knowledge-retrieval, sentiment-analysis

The skills are already implemented as Python code. They don't need new files - just make sure the architecture uses them correctly.

[Full file replacement instructions for all 5 files provided]

## Response snapshot

Rewrote all five files as specified:

1. customer_success_agent.py — switched from GEMINI_API_KEY/gemini-2.5-flash to OPENAI_KEY/gpt-4o-mini; removed send_response from tools list; added analyze_sentiment_tool and decide_escalation_tool; removed rate-limit retry logic for Gemini.

2. tools.py — removed send_response tool (eliminated DB duplicate write); added analyze_sentiment_tool (sentiment-analysis skill) and decide_escalation_tool (escalation-decision skill) as @function_tool decorated async functions; updated search_knowledge_base with relevance_score and source_reference fields; updated module docstring to document new tool execution order.

3. prompts.py — updated tool workflow to 7-step sequence including analyze_sentiment_tool and decide_escalation_tool; added explicit instruction that agent must NOT add greetings/signatures/footers (formatter handles those); updated escalation trigger list to delegate to decide_escalation_tool.

4. formatters.py — added _strip_agent_formatting() helper that strips any greeting, signature, "Need more help?" footer, or "Reply HUMAN" footer the agent accidentally wrote before the formatter adds its own; updated all three channel formatters (_format_email, _format_whatsapp, _format_web_form) to call _strip_agent_formatting() first; updated RESTRICTED_KEYWORDS to use regex patterns with word boundaries; updated analyze_sentiment and check_escalation docstrings to clarify they are pre-agent deterministic checks.

5. message_processor.py — changed APOLOGY_RESPONSES["web_form"] to remove "Need more help?" footer (formatter adds it); changed APOLOGY_RESPONSES["whatsapp"] to remove greeting prefix (formatter adds it); added comment clarifying formatter handles greeting/signature/footer.

## Outcome

- Impact: Eliminated 5 bugs: wrong LLM provider, duplicate DB writes from send_response tool, double "Need more help?" footer, double greeting/signature in formatted responses; integrated all 5 skills into agent tools and formatter pipeline.
- Tests: No automated tests run; changes are targeted bug fixes matching specified replacement content.
- Files: 5 files modified — 4 complete rewrites (agent/, formatters.py) + 1 targeted edit (message_processor.py APOLOGY_RESPONSES dict).
- Next prompts: Write integration tests for format_for_channel to verify no double footers; test agent pipeline end-to-end with gpt-4o-mini.
- Reflection: The send_response tool was an architectural anti-pattern — having the tool both save to DB and format for channel while the processor also saved created guaranteed duplicate messages. Removing it and having the agent output raw text that the processor then saves and formats is the correct separation of concerns.

## Evaluation notes (flywheel)

- Failure modes observed: None during implementation — all changes were deterministic rewrites.
- Graders run and results (PASS/FAIL): none
- Prompt variant (if applicable): none
- Next experiment (smallest change to try): Add a unit test that calls format_for_channel with a response that already contains "Best regards," and assert the output contains exactly one "Best regards,".
