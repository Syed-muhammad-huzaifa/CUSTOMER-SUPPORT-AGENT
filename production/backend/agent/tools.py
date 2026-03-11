"""
Agent tools using @function_tool decorator from OpenAI Agents SDK.

Skills integrated from .claude/skills/:
  - knowledge-retrieval  → search_knowledge_base
  - customer-identification → get_customer_history, identify_customer
  - escalation-decision  → decide_escalation_tool
  - sentiment-analysis   → analyze_sentiment_tool
  - channel-adaptation   → handled by formatters.py (not an agent tool)

Tool execution order enforced by prompts.py:
  1. create_ticket          (MANDATORY FIRST — log every interaction)
  2. get_customer_history   (check returning customer, load context)
  3. analyze_sentiment_tool (detect frustration/anger/urgency)
  4. search_knowledge_base  (max 2 calls with different queries)
  5. decide_escalation_tool (check if escalation needed)
  6. escalate_to_human      (ONLY if escalation decision = true)
  → Agent outputs final response text (NO send_response tool — processor handles delivery)
"""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional
import structlog

from agents import function_tool
from database import queries as db
from embeddings.bge_embeddings import embed_query

logger = structlog.get_logger(__name__)


def _json_default(obj):
    if isinstance(obj, uuid.UUID):
        return str(obj)
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


# ─── SKILL: Customer Identification ──────────────────────────
# Implements customer-identification skill:
# - Look up customer by email/phone across channels
# - Return unified customer_id and conversation count

@function_tool(strict_mode=False)
async def create_ticket(
    customer_id: str,
    issue_summary: str,
    channel: str,
    conversation_id: str,
    priority: str = "medium",
    category: Optional[str] = None,
) -> str:
    """
    Create a support ticket for the customer interaction.
    REQUIRED — must be the first tool called for every interaction.

    Args:
        customer_id: UUID of the identified customer
        issue_summary: Brief description of the issue
        channel: Channel used (email, whatsapp, web_form)
        conversation_id: UUID of the current conversation
        priority: Ticket priority (low, medium, high)
        category: Issue category (technical, billing, general, etc.)
    """
    existing = await db.get_open_ticket_for_conversation(conversation_id)
    if existing:
        logger.info("ticket_reused", ticket_id=str(existing["id"]))
        return json.dumps({"ticket_id": str(existing["id"]), "status": existing["status"]})

    ticket = await db.create_ticket(
        conversation_id=conversation_id,
        customer_id=customer_id,
        source_channel=channel,
        category=category,
        priority=priority,
    )
    logger.info("ticket_created", ticket_id=str(ticket["id"]))
    return json.dumps({"ticket_id": str(ticket["id"]), "status": ticket["status"]})


@function_tool(strict_mode=False)
async def get_customer_history(customer_id: str, limit: int = 5) -> str:
    """
    Retrieve recent conversation history for a customer across all channels.
    Implements customer-identification skill — unified cross-channel history.

    Args:
        customer_id: UUID of the customer
        limit: Maximum number of conversations to retrieve (default 5)
    """
    conversations = await db.get_customer_conversations(customer_id, limit=limit)

    enriched = []
    for conv in conversations:
        conv_id = str(conv["id"])
        messages = await db.get_conversation_messages(conv_id, limit=6)
        enriched.append({
            "conversation_id": conv_id,
            "channel": conv.get("initial_channel"),
            "status": conv.get("status"),
            "started_at": str(conv.get("started_at", "")),
            "messages": [
                {
                    "role": m["role"],
                    "direction": m["direction"],
                    "content": m["content"][:300],
                }
                for m in messages
            ],
        })

    return json.dumps({"conversations": enriched, "count": len(enriched)}, default=_json_default)


# ─── SKILL: Sentiment Analysis ────────────────────────────────
# Implements sentiment-analysis skill:
# - Score 0.0 (very negative) → 1.0 (very positive)
# - Channel-aware: WhatsApp casual tone adjusted
# - Detects: anger, frustration, satisfaction, gratitude
# - Escalation recommended if score < 0.3

POSITIVE_WORDS = ["thank", "great", "excellent", "love", "perfect", "awesome", "good", "nice", "appreciate", "helpful", "solved", "works"]
NEGATIVE_WORDS = ["frustrated", "angry", "disappointed", "broken", "not working", "failed", "error", "issue", "problem", "wrong", "can't", "cannot", "stuck", "useless", "terrible", "awful"]
ANGER_WORDS = ["terrible", "awful", "useless", "broken", "unacceptable", "ridiculous", "worst", "hate", "incompetent", "scam", "fraud"]
GRATITUDE_WORDS = ["thank", "thanks", "appreciate", "helpful", "grateful"]
FRUSTRATION_WORDS = ["still", "again", "why", "still not", "not working", "doesn't work", "keeps", "wasted"]

@function_tool(strict_mode=False)
async def analyze_sentiment_tool(message_text: str, channel: str = "email") -> str:
    """
    Analyze customer message sentiment with channel-aware interpretation.
    Implements sentiment-analysis skill — detect frustration/anger for escalation.

    Args:
        message_text: The customer message to analyze
        channel: Source channel (email, whatsapp, web_form)

    Returns:
        JSON with sentiment_score (0-1), sentiment_label, detected_emotions, escalation_recommended
    """
    text_lower = message_text.lower()

    # Detect ALL CAPS (email shouting indicator)
    words = message_text.split()
    caps_ratio = sum(1 for w in words if w.isupper() and len(w) > 2) / max(len(words), 1)
    caps_penalty = -0.15 if caps_ratio > 0.7 else 0.0

    # Excessive punctuation
    punct_penalty = -0.10 if message_text.count("!") >= 3 or message_text.count("?") >= 3 else 0.0

    # Emotion detection
    detected_emotions = []
    anger_count = sum(1 for w in ANGER_WORDS if w in text_lower)
    frustration_count = sum(1 for w in FRUSTRATION_WORDS if w in text_lower)
    positive_count = sum(1 for w in POSITIVE_WORDS if w in text_lower)
    negative_count = sum(1 for w in NEGATIVE_WORDS if w in text_lower)
    gratitude_count = sum(1 for w in GRATITUDE_WORDS if w in text_lower)

    if anger_count > 0:
        detected_emotions.append("anger")
    if frustration_count > 0:
        detected_emotions.append("frustration")
    if gratitude_count > 0:
        detected_emotions.append("gratitude")
    if positive_count > 0:
        detected_emotions.append("satisfaction")

    # Base score
    total_signals = positive_count + negative_count + anger_count or 1
    base_score = 0.5 + (positive_count - negative_count - anger_count * 1.5) / total_signals * 0.4

    # Channel adjustment (WhatsApp casual = +0.05)
    channel_adj = 0.05 if channel == "whatsapp" else 0.0

    score = max(0.0, min(1.0, base_score + caps_penalty + punct_penalty + channel_adj))

    if score < 0.3:
        label = "negative"
        if not detected_emotions:
            detected_emotions = ["frustrated"]
    elif score < 0.6:
        label = "neutral"
        if not detected_emotions:
            detected_emotions = ["neutral"]
    else:
        label = "positive"

    escalation_recommended = score < 0.3

    return json.dumps({
        "sentiment_score": round(score, 2),
        "sentiment_label": label,
        "detected_emotions": detected_emotions,
        "escalation_recommended": escalation_recommended,
        "confidence": 0.80,
    })


# ─── SKILL: Knowledge Retrieval ──────────────────────────────
# Implements knowledge-retrieval skill:
# - Vector similarity search via pgvector
# - Jina embeddings (1024-dim)
# - Threshold 0.5 primary, 0.4 fallback
# - Returns snippets with relevance scores

@function_tool(strict_mode=False)
async def search_knowledge_base(query: str, max_results: int = 5) -> str:
    """
    Search FlowForge product documentation for relevant information.
    Implements knowledge-retrieval skill — semantic vector search via pgvector.
    Call up to 2 times with different query phrasings before giving up.

    Args:
        query: The customer's question or search query
        max_results: Maximum number of results to return (default 5)

    Returns:
        JSON with relevant document snippets and relevance scores.
        Empty results means the topic is not in our documentation.
    """
    start = time.monotonic()
    embedding = embed_query(query)

    # Primary search (threshold 0.5)
    results = await db.search_knowledge_base(
        embedding=embedding,
        threshold=0.5,
        max_results=max_results,
    )

    # Fallback with lower threshold if nothing found
    if not results:
        results = await db.search_knowledge_base(
            embedding=embedding,
            threshold=0.4,
            max_results=max_results,
        )

    latency_ms = int((time.monotonic() - start) * 1000)
    logger.info("kb_search", query=query[:60], results=len(results), latency_ms=latency_ms)

    formatted = [
        {
            "title": r["title"],
            "content": r["content"][:800],
            "category": r.get("category"),
            "relevance_score": round(float(r["similarity"]), 3),
            "source_reference": f"lines {r.get('line_start', '?')}-{r.get('line_end', '?')}",
        }
        for r in results
    ]

    return json.dumps({
        "results": formatted,
        "total_results": len(formatted),
        "query": query,
        "search_time_ms": latency_ms,
    })


# ─── SKILL: Escalation Decision ──────────────────────────────
# Implements escalation-decision skill:
# - Keyword detection (pricing, legal, refunds, threats)
# - Sentiment trend analysis
# - Failed resolution detection
# - Context-aware matching (word boundaries)

ESCALATION_KEYWORDS = {
    "pricing_or_billing": [r"\bpric(e|ing)\b", r"\bcost\b", r"\bplan\b", r"\bupgrade\b", r"\bdiscount\b", r"\bbilling\b", r"\binvoice\b", r"\bpayment\b", r"\bsubscription\b"],
    "legal_or_compliance": [r"\blawyer\b", r"\bsue\b", r"\blegal\b", r"\bGDPR\b", r"\bDPA\b", r"\bcontract\b", r"\bSLA\b", r"\bCCPA\b", r"\bHIPAA\b"],
    "refund_or_cancellation": [r"\brefund\b", r"\bcancel\b", r"\bchargeback\b", r"\bmoney back\b", r"\breimburse\b"],
    "explicit_human_request": [r"\bhuman\b", r"\breal person\b", r"\blive agent\b", r"\brepresentative\b", r"\btalk to someone\b"],
    "security_report": [r"\bvulnerability\b", r"\bbreach\b", r"\bexploit\b", r"\bsecurity flaw\b", r"\bhacked\b"],
    "enterprise_feature": [r"\bSSO\b", r"\bSCIM\b", r"\bself.hosted\b", r"\bdedicated support\b", r"\bwhite.label\b"],
    "roadmap_request": [r"\bwhen will you\b", r"\bdo you plan\b", r"\bfuture feature\b", r"\bon the roadmap\b"],
}

@function_tool(strict_mode=False)
async def decide_escalation_tool(
    message_text: str,
    sentiment_score: float,
    search_attempts: int = 0,
    search_results_count: int = 0,
) -> str:
    """
    Make final escalation decision based on keyword detection, sentiment, and search failures.
    Implements escalation-decision skill.

    Args:
        message_text: Customer message text
        sentiment_score: Current sentiment score 0-1 (from analyze_sentiment_tool)
        search_attempts: Number of knowledge base searches attempted
        search_results_count: Total results found across all searches

    Returns:
        JSON with should_escalate bool, reason code, detected keywords, and context
    """
    detected_keywords = []

    # Step 1: Keyword detection (immediate escalation)
    for reason_code, patterns in ESCALATION_KEYWORDS.items():
        for pattern in patterns:
            if re.search(pattern, message_text, re.IGNORECASE):
                detected_keywords.append(reason_code)
                logger.info("escalation_keyword_detected", reason=reason_code)
                return json.dumps({
                    "should_escalate": True,
                    "reason": reason_code,
                    "detected_keywords": [reason_code],
                    "sentiment_trend": "unknown",
                    "context": f"Escalation triggered by keyword match: {reason_code}",
                })

    # Step 2: Sentiment threshold
    if sentiment_score < 0.3:
        return json.dumps({
            "should_escalate": True,
            "reason": "high_negative_sentiment",
            "detected_keywords": [],
            "sentiment_trend": "negative",
            "context": f"Customer sentiment score {sentiment_score:.2f} below threshold 0.3",
        })

    # Step 3: Failed resolution (no KB results after 2 searches)
    if search_attempts >= 2 and search_results_count == 0:
        return json.dumps({
            "should_escalate": True,
            "reason": "no_information_found",
            "detected_keywords": [],
            "sentiment_trend": "stable",
            "context": f"Knowledge base returned 0 results after {search_attempts} searches",
        })

    return json.dumps({
        "should_escalate": False,
        "reason": None,
        "detected_keywords": [],
        "sentiment_trend": "stable",
        "context": "No escalation triggers detected",
    })


# ─── Escalation Executor ─────────────────────────────────────

@function_tool(strict_mode=False)
async def escalate_to_human(
    ticket_id: str,
    conversation_id: str,
    reason: str,
    urgency: str = "medium",
    customer_message: str = "",
) -> str:
    """
    Escalate the conversation to a human agent.
    Call this ONLY after decide_escalation_tool returns should_escalate=true.

    Args:
        ticket_id: UUID of the current ticket
        conversation_id: UUID of the current conversation
        reason: Reason code (from decide_escalation_tool)
        urgency: Escalation urgency (low, medium, high)
        customer_message: The customer's original message text
    """
    from kafka.producer import publish
    from kafka.topics import TOPIC_ESCALATIONS
    from kafka.schemas import EscalationEvent

    await db.escalate_conversation(conversation_id, escalated_to="support-queue")
    # Update ticket status so the dashboard reflects the escalation immediately
    try:
        await db.update_ticket_status(ticket_id, "escalated")
    except Exception as exc:
        logger.warning("escalate_ticket_status_failed", error=str(exc))

    escalation = EscalationEvent(
        ticket_id=ticket_id,
        conversation_id=conversation_id,
        reason_code=reason,
        urgency=urgency,
        customer_context={"message_preview": customer_message[:200]},
    )
    try:
        await publish(TOPIC_ESCALATIONS, escalation, key=conversation_id)
    except Exception as exc:
        logger.warning("escalation_kafka_publish_failed", error=str(exc))

    logger.info("escalated_to_human", escalation_id=escalation.escalation_id, reason=reason)
    return json.dumps({"escalation_id": escalation.escalation_id, "status": "escalated"})
