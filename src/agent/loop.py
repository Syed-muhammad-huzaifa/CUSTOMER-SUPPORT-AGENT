"""
loop.py — The core customer interaction loop.

Ties together all 6 steps + conversation memory:
  1. Normalize   — raw channel payload → InboundMessage
  2. Get/Create conversation context — track history, sentiment, topics
  3. Escalation pre-check — catch restricted topics before any KB search
  4. KB Search   — find relevant docs (max 2 attempts)
  5. Escalation post-check — escalate if KB exhausted
  6. Generate    — call Claude with docs context
  7. Format      — apply channel-specific formatting
  8. Update conversation — save message, sentiment, topics, status

Returns a ProcessResult with everything needed for the caller.
"""

from dataclasses import dataclass, field
from typing import Optional, List

from .normalizer import normalize, InboundMessage
from .knowledge  import search, SearchResult, MAX_SEARCHES_PER_TICKET
from .escalation import check as escalation_check, escalation_response, EscalationDecision
from .responder  import generate, format_for_channel
from .conversation import (
    get_manager,
    ConversationContext,
    Message,
    calculate_sentiment,
    extract_topics,
)


@dataclass
class ProcessResult:
    message: InboundMessage
    escalation: EscalationDecision
    kb_results: List[SearchResult]
    kb_search_count: int
    response_text: str
    is_escalated: bool
    conversation: Optional[ConversationContext] = None
    ticket_id: str = ""         # populated by persistence layer later


def process(raw_payload: dict) -> ProcessResult:
    """
    Main entry point.  Pass raw channel payload dict → get ProcessResult.

    Usage
    -----
    result = process({
        "channel": "email",
        "customer_email": "user@example.com",
        "subject": "How to bulk assign issues?",
        "content": "Is there a way to assign 50 issues to one person at once?",
    })
    print(result.response_text)
    """

    # ── Step 1: Normalize ─────────────────────────────────────────────────────
    msg = normalize(raw_payload)

    # ── Step 2: Get/Create conversation context ──────────────────────────────
    manager = get_manager()
    phone = raw_payload.get('customer_phone') if msg.channel == 'whatsapp' else None
    conversation = manager.get_or_create(
        customer_id=msg.customer_id,
        channel=msg.channel,
        phone=phone,
        display_name=msg.display_name,
    )

    # Add customer message to history
    customer_msg = Message(
        message_id=msg.message_id,
        timestamp=msg.received_at,
        channel=msg.channel,
        content=msg.content,
        is_customer=True,
    )
    manager.add_message(msg.customer_id, customer_msg)

    # ── Step 3: Pre-check escalation (before wasting KB searches) ────────────
    pre_decision = escalation_check(msg, kb_search_count=0)

    if pre_decision.should_escalate:
        return _build_escalated_result(msg, pre_decision, kb_results=[], search_count=0, conversation=conversation)

    # Handle empty message — ask customer to resend, no escalation yet
    if not msg.content.strip():
        reply = _empty_message_reply(msg.channel)
        _save_agent_response(manager, msg.customer_id, reply, msg.channel, escalated=False)
        return ProcessResult(
            message=msg,
            escalation=pre_decision,
            kb_results=[],
            kb_search_count=0,
            response_text=reply,
            is_escalated=False,
            conversation=conversation,
        )

    # ── Step 4: KB Search (max 2 attempts) ───────────────────────────────────
    kb_results: List[SearchResult] = []
    search_count = 0

    # First search: use full message content
    results = search(msg.content, top_k=3)
    search_count += 1

    if results:
        kb_results = results
    else:
        # Second search: use subject if available (different angle)
        if msg.subject and search_count < MAX_SEARCHES_PER_TICKET:
            results2 = search(msg.subject, top_k=3)
            search_count += 1
            if results2:
                kb_results = results2

    # ── Step 5: Post-check escalation (KB exhausted?) ────────────────────────
    post_decision = escalation_check(msg, kb_search_count=search_count if not kb_results else 0)

    if post_decision.should_escalate:
        return _build_escalated_result(msg, post_decision, kb_results, search_count, conversation)

    # ── Steps 6 & 7: Generate + Format ───────────────────────────────────────
    name         = (msg.display_name or "").split()[0] if msg.display_name else ""
    raw_body     = generate(msg, kb_results, search_count)
    formatted    = format_for_channel(raw_body, msg.channel, name)

    # ── Step 8: Update conversation context ──────────────────────────────────
    # Calculate sentiment
    from .escalation import _ABUSE_PATTERNS, _POSITIVE_KEYWORDS
    import re
    has_negative = any(re.search(p, msg.content, re.IGNORECASE) for p in _ABUSE_PATTERNS)
    has_positive = bool(_POSITIVE_KEYWORDS.search(msg.content))
    sentiment = calculate_sentiment(msg.content, False, has_negative, has_positive)
    manager.update_sentiment(msg.customer_id, sentiment)

    # Extract and add topics
    topics = extract_topics(kb_results, None)
    for topic in topics:
        manager.add_topic(msg.customer_id, topic)

    # Update resolution status
    manager.set_resolution_status(msg.customer_id, "solved")

    # Save agent response
    _save_agent_response(manager, msg.customer_id, formatted, msg.channel, escalated=False)

    return ProcessResult(
        message=msg,
        escalation=post_decision,
        kb_results=kb_results,
        kb_search_count=search_count,
        response_text=formatted,
        is_escalated=False,
        conversation=conversation,
    )


# ── helpers ───────────────────────────────────────────────────────────────────

def _build_escalated_result(
    msg: InboundMessage,
    decision: EscalationDecision,
    kb_results: List[SearchResult],
    search_count: int,
    conversation: ConversationContext,
) -> ProcessResult:
    customer_name = msg.display_name or ""
    reply = escalation_response(decision, msg.channel, customer_name)

    # Update conversation context for escalation
    manager = get_manager()

    # Calculate sentiment (escalation = negative)
    from .escalation import _ABUSE_PATTERNS, _POSITIVE_KEYWORDS
    import re
    has_negative = any(re.search(p, msg.content, re.IGNORECASE) for p in _ABUSE_PATTERNS)
    has_positive = bool(_POSITIVE_KEYWORDS.search(msg.content))
    sentiment = calculate_sentiment(msg.content, True, has_negative, has_positive)
    manager.update_sentiment(msg.customer_id, sentiment)

    # Add escalation reason as topic
    if decision.reason:
        manager.add_topic(msg.customer_id, decision.reason)

    # Update resolution status
    manager.set_resolution_status(msg.customer_id, "escalated")

    # Save agent response
    _save_agent_response(manager, msg.customer_id, reply, msg.channel,
                        escalated=True, escalation_reason=decision.reason)

    return ProcessResult(
        message=msg,
        escalation=decision,
        kb_results=kb_results,
        kb_search_count=search_count,
        response_text=reply,
        is_escalated=True,
        conversation=conversation,
    )


def _save_agent_response(manager, customer_id: str, response: str, channel: str,
                        escalated: bool, escalation_reason: Optional[str] = None):
    """Save agent response to conversation history."""
    from datetime import datetime, timezone
    agent_msg = Message(
        message_id=f"agent-{datetime.now(timezone.utc).timestamp()}",
        timestamp=datetime.now(timezone.utc).isoformat(),
        channel=channel,
        content=response,
        is_customer=False,
        escalated=escalated,
        escalation_reason=escalation_reason,
    )
    manager.add_message(customer_id, agent_msg)


def _empty_message_reply(channel: str) -> str:
    if channel == "whatsapp":
        return "Hey! It looks like your message came through empty. Could you resend it? 🚀"
    elif channel == "email":
        return (
            "Hi,\n\n"
            "It looks like your message came through empty. "
            "Could you please resend your question?\n\n"
            "Best regards,\n"
            "FlowForge AI Support Team\n"
            "support@flowforge.app\n"
            "https://flowforge.app\n"
            "(This response was generated by our AI assistant — feel free to reply for more help)"
        )
    else:
        return (
            "Hi,\n\n"
            "It looks like your message came through empty. "
            "Could you please resend your question?\n\n"
            "Need more help? Just reply here or email support@flowforge.app"
        )
