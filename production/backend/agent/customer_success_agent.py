"""
Customer Success FTE Agent using OpenAI Agents SDK + OpenAI gpt-4o-mini.
Uses official OpenAI API directly.

# GEMINI CODE COMMENTED OUT — switched to OpenAI for reliability
# gemini_client = AsyncOpenAI(
#     api_key=os.environ.get("GEMINI_API_KEY", ""),
#     base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
# )
# model="gemini-2.5-flash"
"""

from __future__ import annotations

import asyncio
import os
from typing import Optional
import structlog

from agents import (
    Agent, Runner,
    AsyncOpenAI, OpenAIChatCompletionsModel,
    set_tracing_disabled,
)

from .prompts import CUSTOMER_SUCCESS_SYSTEM_PROMPT
from .tools import (
    search_knowledge_base,
    create_ticket,
    get_customer_history,
    escalate_to_human,
    analyze_sentiment_tool,
    decide_escalation_tool,
)

logger = structlog.get_logger(__name__)
set_tracing_disabled(True)


def build_agent() -> Agent:
    """Build and return the Customer Success agent."""
    api_key = os.environ.get("OPENAI_KEY", "").strip()
    if not api_key:
        raise ValueError("OPENAI_KEY environment variable not set")

    client = AsyncOpenAI(api_key=api_key)

    agent = Agent(
        name="FlowForge Customer Success Agent",
        instructions=CUSTOMER_SUCCESS_SYSTEM_PROMPT,
        model=OpenAIChatCompletionsModel(
            model="gpt-4o-mini",
            openai_client=client,
        ),
        tools=[
            create_ticket,
            get_customer_history,
            search_knowledge_base,
            escalate_to_human,
            analyze_sentiment_tool,
            decide_escalation_tool,
        ],
    )
    logger.info("agent_initialized", name=agent.name, model="gpt-4o-mini")
    return agent


_agent: Optional[Agent] = None


def get_agent() -> Agent:
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


async def process_message(
    message: str,
    channel: str,
    context: Optional[dict] = None,
) -> str:
    """
    Process a customer message through the agent and return raw response text.
    Formatting and sending is handled by the caller (message_processor.py).
    """
    agent = get_agent()

    context_parts = []
    if context:
        for key, label in [
            ("customer_id", "Customer ID"),
            ("conversation_id", "Conversation ID"),
            ("customer_email", "Customer Email"),
            ("customer_phone", "Customer Phone"),
            ("customer_name", "Customer Name"),
        ]:
            if context.get(key):
                context_parts.append(f"{label}: {context[key]}")

    context_info = "\n".join(context_parts) + "\n\n" if context_parts else ""

    # Load previous conversation messages for context
    history_text = ""
    conversation_id = context.get("conversation_id") if context else None
    if conversation_id:
        from database import queries as db
        prev_messages = await db.get_conversation_messages(conversation_id, limit=10)
        prev_messages = [m for m in prev_messages if not (
            m["direction"] == "inbound" and m["content"].strip() == message.strip()
        )]
        if prev_messages:
            history_lines = []
            for m in prev_messages:
                role_label = "Customer" if m["role"] == "customer" else "Agent"
                history_lines.append(f"{role_label}: {m['content'].strip()}")
            history_text = "--- Previous Conversation ---\n" + "\n\n".join(history_lines) + "\n--- End of History ---\n\n"

    full_input = f"Channel: {channel}\n{context_info}{history_text}Customer Message: {message}"

    logger.info("processing_message", channel=channel, message_len=len(message),
                history_turns=len(prev_messages) if conversation_id else 0)

    try:
        result = await asyncio.wait_for(
            Runner.run(agent, input=full_input),
            timeout=90.0,
        )
    except asyncio.TimeoutError:
        logger.error("agent_timeout", channel=channel, message_len=len(message))
        raise RuntimeError("Agent timed out after 90 seconds")

    output = result.final_output or ""
    logger.info("agent_response_ready", output_len=len(output))
    return output
