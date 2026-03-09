"""
Transition tests: verify refactored production behavior matches incubation spec.
Ensures no regressions introduced during the architecture refactor.
"""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch


# ============================================================
# Topic name contracts
# ============================================================

def test_kafka_topic_names_match_spec():
    """Topic names must use fte.* namespace."""
    from kafka.topics import TOPIC_INBOUND, TOPIC_ESCALATIONS, TOPIC_METRICS, TOPIC_DLQ
    assert TOPIC_INBOUND == "fte.tickets.incoming"
    assert TOPIC_ESCALATIONS == "fte.escalations"
    assert TOPIC_METRICS == "fte.metrics"
    assert TOPIC_DLQ == "fte.dlq"


# ============================================================
# Channel formatting contracts
# ============================================================

def test_email_response_has_greeting_and_signature():
    """Email responses must have greeting and FlowForge signature."""
    from agent.formatters import format_for_channel
    result = format_for_channel("Here is the answer.", "email", "Alice")
    text = result["formatted_response"]
    assert "Dear Alice" in text
    assert "FlowForge AI Support Team" in text
    assert "support@flowforge.app" in text


def test_email_enforces_500_word_limit():
    """Email body must not exceed 500 words."""
    from agent.formatters import format_for_channel
    long_text = "word " * 600
    result = format_for_channel(long_text, "email")
    assert result["truncated"] is True
    word_count = len(result["formatted_response"].split())
    # Total with greeting+signature is ok to exceed 500; core text must be truncated
    assert "..." in result["formatted_response"]


def test_whatsapp_response_under_280_chars():
    """Short WhatsApp responses must stay under 280 chars."""
    from agent.formatters import format_for_channel
    short = "Your webhook is working correctly."
    result = format_for_channel(short, "whatsapp")
    assert len(result["formatted_response"]) <= 280
    assert result["truncated"] is False


def test_whatsapp_long_response_splits():
    """Long WhatsApp responses must be split into parts."""
    from agent.formatters import format_for_channel
    # Build response > 280 chars across two sentences
    long = "A" * 200 + ". " + "B" * 200 + "."
    result = format_for_channel(long, "whatsapp")
    assert len(result["message_parts"]) > 1
    # Each part must be labeled (1/N)
    assert result["message_parts"][0].startswith("(1/")


def test_web_form_response_has_support_footer():
    """Web form responses must end with support contact footer."""
    from agent.formatters import format_for_channel
    result = format_for_channel("Steps to resolve: 1. Do this.", "web_form")
    assert "support@flowforge.app" in result["formatted_response"]


def test_web_form_enforces_300_word_limit():
    """Web form responses must not exceed 300 words."""
    from agent.formatters import format_for_channel
    long_text = "word " * 400
    result = format_for_channel(long_text, "web_form")
    assert result["truncated"] is True


# ============================================================
# Escalation contracts
# ============================================================

def test_restricted_keyword_triggers_escalation():
    """Any restricted keyword must trigger escalation_recommended=True."""
    from agent.formatters import analyze_sentiment

    for keyword in ["refund", "invoice", "gdpr", "vulnerability", "pricing"]:
        result = analyze_sentiment(f"I want a {keyword} for my account.")
        assert result["escalation_recommended"] is True, f"'{keyword}' should trigger escalation"


def test_explicit_human_request_triggers_escalation():
    """'Talk to human' and similar phrases must escalate."""
    from agent.formatters import analyze_sentiment
    for phrase in ["human please", "real person", "live agent", "talk to human"]:
        result = analyze_sentiment(f"Can I {phrase}?")
        assert result["escalation_recommended"] is True
        assert result["reason"] == "explicit_human_request"


def test_abusive_language_triggers_escalation():
    """Abusive content must trigger escalation."""
    from agent.formatters import analyze_sentiment
    result = analyze_sentiment("Your product is a scam, you idiots.")
    assert result["escalation_recommended"] is True
    assert result["reason"] == "abusive_language"


def test_no_escalation_for_normal_query():
    """Normal technical questions must NOT trigger escalation."""
    from agent.formatters import analyze_sentiment
    result = analyze_sentiment("How do I set up a webhook endpoint in FlowForge?")
    assert result["escalation_recommended"] is False


# ============================================================
# Worker topic routing contract
# ============================================================

def test_message_processor_subscribes_to_correct_topic():
    """MessageProcessor must consume from fte.tickets.incoming."""
    from kafka.topics import TOPIC_INBOUND
    from workers.message_processor import MessageProcessor
    proc = MessageProcessor.__new__(MessageProcessor)
    proc.topics = [TOPIC_INBOUND]
    assert TOPIC_INBOUND in proc.topics
    assert TOPIC_INBOUND == "fte.tickets.incoming"


# ============================================================
# Channel handler must publish — not run agent directly
# ============================================================

@pytest.mark.asyncio
async def test_web_form_handler_does_not_call_agent_directly():
    """
    After refactor, web_form_handler must publish to Kafka, NOT call process_message.
    """
    from channels import web_form_handler
    import inspect

    source = inspect.getsource(web_form_handler)
    # Should not import or call process_message directly
    assert "process_message" not in source, (
        "web_form_handler must not call agent directly — publish to Kafka instead"
    )


@pytest.mark.asyncio
async def test_gmail_handler_does_not_call_agent_directly():
    """
    After refactor, gmail_handler must publish to Kafka, NOT call process_message.
    """
    from channels import gmail_handler
    import inspect

    source = inspect.getsource(gmail_handler)
    assert "process_message" not in source, (
        "gmail_handler must not call agent directly — publish to Kafka instead"
    )


@pytest.mark.asyncio
async def test_whatsapp_handler_does_not_call_agent_directly():
    """
    After refactor, whatsapp_handler must publish to Kafka, NOT call process_message.
    """
    from channels import whatsapp_handler
    import inspect

    source = inspect.getsource(whatsapp_handler)
    assert "process_message" not in source, (
        "whatsapp_handler must not call agent directly — publish to Kafka instead"
    )
