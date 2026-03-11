"""
Channel formatting — implements channel-adaptation skill.

Skill rules:
  Email:     Formal, 100-500 words, greeting + signature
  WhatsApp:  Casual, <280 chars per message, split if longer
  Web Form:  Semi-formal, ≤300 words, support footer

CRITICAL: Strip any greeting/signature already in the text before adding ours.
This prevents double greeting/signature when agent accidentally adds them.
"""

from __future__ import annotations

import re
from typing import Optional


def format_for_channel(
    response_text: str,
    channel: str,
    customer_name: Optional[str] = None,
) -> dict:
    """
    Format raw agent response for the target delivery channel.
    Implements channel-adaptation skill.

    Returns:
        {
            "formatted_response": str,
            "message_parts": list[str],
            "truncated": bool,
            "channel": str,
        }
    """
    if not response_text or not response_text.strip():
        response_text = "We've received your message and our team will follow up shortly."

    if channel == "email":
        return _format_email(response_text, customer_name)
    elif channel == "whatsapp":
        return _format_whatsapp(response_text, customer_name)
    else:
        return _format_web_form(response_text, customer_name)


def _strip_agent_formatting(text: str) -> str:
    """
    Remove any greeting/signature the agent accidentally added.
    The formatter is the single source of truth for greetings and signatures.
    """
    text = text.strip()

    # Strip greetings: "Hi Ahmed," / "Dear Ahmed," / "Hello there,"
    text = re.sub(
        r"^(Hi|Dear|Hello)\s+[\w\s]+[,.]?\s*\n+",
        "",
        text,
        flags=re.IGNORECASE,
    )

    # Strip "Best regards" signature block
    text = re.sub(
        r"\n+Best regards[\s\S]*$",
        "",
        text,
        flags=re.IGNORECASE,
    )

    # Strip "Need more help?" footer (formatter adds this for web_form)
    text = re.sub(
        r"\n*Need more help\?.*$",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    # Strip "Reply HUMAN" WhatsApp footer
    text = re.sub(
        r"\n*Reply HUMAN.*$",
        "",
        text,
        flags=re.IGNORECASE,
    )

    return text.strip()


def _format_email(response_text: str, customer_name: Optional[str] = None) -> dict:
    """Formal email: greeting + body (≤500 words) + signature."""
    body = _strip_agent_formatting(response_text)

    words = body.split()
    truncated = len(words) > 500
    if truncated:
        body = " ".join(words[:490]) + "..."

    greeting = f"Hi {customer_name},\n\n" if customer_name else "Hi there,\n\n"
    signature = "\n\nBest regards,\nFlowForge Support Team\nsupport@flowforge.app"
    formatted = greeting + body + signature

    return {
        "formatted_response": formatted,
        "message_parts": [formatted],
        "truncated": truncated,
        "channel": "email",
    }


def _format_whatsapp(response_text: str, customer_name: Optional[str] = None) -> dict:
    """Casual WhatsApp: greeting + split into ≤280-char parts."""
    body = _strip_agent_formatting(response_text)

    name_part = customer_name.split()[0] if customer_name else ""
    greeting = f"Hey {name_part}! " if name_part else "Hey! "
    full_text = greeting + body

    if len(full_text) <= 280:
        return {
            "formatted_response": full_text,
            "message_parts": [full_text],
            "truncated": False,
            "channel": "whatsapp",
        }

    # Split at sentence boundaries
    sentences = re.split(r"(?<=[.!?])\s+", full_text)
    parts: list[str] = []
    current = ""
    for sentence in sentences:
        if len(current) + len(sentence) + 1 <= 280:
            current += (" " if current else "") + sentence
        else:
            if current:
                parts.append(current)
            current = sentence
    if current:
        parts.append(current)

    if len(parts) > 1:
        labeled = [f"({i+1}/{len(parts)}) {p}" for i, p in enumerate(parts)]
    else:
        labeled = parts

    return {
        "formatted_response": "\n\n".join(labeled),
        "message_parts": labeled,
        "truncated": False,
        "channel": "whatsapp",
    }


def _format_web_form(response_text: str, customer_name: Optional[str] = None) -> dict:
    """Semi-formal web form: greeting + body (≤300 words) + support footer."""
    body = _strip_agent_formatting(response_text)

    words = body.split()
    truncated = len(words) > 300
    if truncated:
        body = " ".join(words[:295]) + "..."

    greeting = f"Hello {customer_name},\n\n" if customer_name else "Hello,\n\n"
    footer = "\n\nNeed more help? Contact us at support@flowforge.app"
    formatted = greeting + body + footer

    return {
        "formatted_response": formatted,
        "message_parts": [formatted],
        "truncated": truncated,
        "channel": "web_form",
    }


# ─── Sentiment + Escalation helpers ─────────────────────────
# Used by message_processor for pre-agent deterministic checks.
# Full sentiment-analysis and escalation-decision skills are
# implemented as agent tools in tools.py.

IMMEDIATE_ESCALATION_PHRASES = [
    "human please", "real person", "live agent", "talk to human",
    "speak to someone", "speak with a person", "get a human",
    "give to human", "transfer to human", "connect me to", "transfer me to",
    "human agent", "talk to agent", "speak to agent", "speak with agent",
    "want a human", "need a human", "want an agent", "need an agent",
    "escalate", "talk to support", "speak to support",
]

RESTRICTED_KEYWORDS = [
    r"\bpric(e|ing)\b", r"\binvoice\b", r"\brefund\b", r"\bchargeback\b",
    r"\bgdpr\b", r"\bdpa\b", r"\bcontract\b", r"\bvulnerability\b", r"\bbreach\b",
    r"\bscim\b", r"\bsso\b", r"\bself.hosted\b",
]

ABUSIVE_PATTERNS = [
    "idiot", "stupid", "useless", "terrible", "awful", "hate",
    "worst", "incompetent", "scam", "fraud",
]

POSITIVE_WORDS = ["thank", "great", "excellent", "love", "perfect", "awesome", "good", "nice", "appreciate", "works"]
NEGATIVE_WORDS = ["frustrated", "angry", "disappointed", "broken", "not working", "failed", "error", "issue", "problem", "wrong", "can't", "cannot", "stuck"]


def analyze_sentiment(message_text: str) -> dict:
    """
    Deterministic pre-agent sentiment analysis (no LLM).
    Used by processor for immediate pre-checks before calling the agent.
    Full skill implementation is in analyze_sentiment_tool (tools.py).
    """
    text_lower = message_text.lower()

    for phrase in IMMEDIATE_ESCALATION_PHRASES:
        if phrase in text_lower:
            return {
                "sentiment_score": 0.1,
                "detected_emotions": ["frustrated", "escalation_request"],
                "escalation_recommended": True,
                "reason": "explicit_human_request",
            }

    for pattern in RESTRICTED_KEYWORDS:
        if re.search(pattern, text_lower):
            return {
                "sentiment_score": 0.3,
                "detected_emotions": ["neutral"],
                "escalation_recommended": True,
                "reason": f"restricted_topic",
            }

    abusive_count = sum(1 for w in ABUSIVE_PATTERNS if w in text_lower)
    if abusive_count > 0:
        return {
            "sentiment_score": 0.05,
            "detected_emotions": ["hostile", "abusive"],
            "escalation_recommended": True,
            "reason": "abusive_language",
        }

    positive_count = sum(1 for w in POSITIVE_WORDS if w in text_lower)
    negative_count = sum(1 for w in NEGATIVE_WORDS if w in text_lower)
    total = positive_count + negative_count or 1
    score = max(0.0, min(1.0, 0.5 + (positive_count - negative_count) / total * 0.4))

    escalate = score < 0.25
    emotions = ["frustrated"] if score < 0.3 else ["neutral"] if score < 0.7 else ["satisfied"]

    return {
        "sentiment_score": round(score, 2),
        "detected_emotions": emotions,
        "escalation_recommended": escalate,
        "reason": "negative_sentiment" if escalate else None,
    }


def check_escalation(
    message_text: str,
    sentiment_result: dict,
    conversation_message_count: int = 0,
    already_escalated: bool = False,
) -> dict:
    """
    Final escalation decision for pre-agent deterministic check.
    Full skill implementation is in decide_escalation_tool (tools.py).
    """
    if already_escalated:
        return {"should_escalate": False, "reason_code": None, "urgency": "low", "summary": "Already escalated"}

    if sentiment_result.get("escalation_recommended"):
        reason = sentiment_result.get("reason", "negative_sentiment")
        urgency = "high" if reason == "explicit_human_request" else "medium"
        return {"should_escalate": True, "reason_code": reason, "urgency": urgency, "summary": f"Escalating: {reason}"}

    if conversation_message_count > 10:
        return {"should_escalate": True, "reason_code": "conversation_overload", "urgency": "medium", "summary": "Conversation exceeded 10 messages"}

    return {"should_escalate": False, "reason_code": None, "urgency": "low", "summary": "No escalation needed"}
