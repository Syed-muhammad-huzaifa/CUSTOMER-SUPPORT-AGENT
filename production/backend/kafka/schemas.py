"""
Pydantic models for all Kafka event schemas.
Topics: fte.tickets.incoming, fte.escalations, fte.metrics, fte.dlq
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Literal
from pydantic import BaseModel, Field
import uuid


def _utcnow() -> datetime:
    """Return current UTC time (timezone-aware). Replaces deprecated datetime.utcnow()."""
    return datetime.now(timezone.utc)


# ============================================================
# fte.tickets.incoming
# Normalized inbound message from any channel
# ============================================================

class InboundMessageMetadata(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None
    subject: Optional[str] = None
    profile_name: Optional[str] = None       # WhatsApp profile name
    gmail_message_id: Optional[str] = None   # Gmail dedup ID
    gmail_thread_id: Optional[str] = None    # Gmail thread for reply continuity
    twilio_message_sid: Optional[str] = None
    conversation_id: Optional[str] = None    # Pre-created conversation (web_form only)
    timestamp: datetime = Field(default_factory=_utcnow)


class InboundMessage(BaseModel):
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    channel: Literal["email", "whatsapp", "web_form"]
    content: str
    metadata: InboundMessageMetadata = Field(default_factory=InboundMessageMetadata)


# ============================================================
# fte.escalations
# Published when a conversation is escalated to human
# ============================================================

ESCALATION_REASON_CODES = [
    "pricing_inquiry",
    "refund_request",
    "legal_complaint",
    "data_privacy",
    "security_incident",
    "billing_dispute",
    "account_suspension",
    "enterprise_contract",
    "negative_sentiment",
    "explicit_human_request",
    "information_not_found_in_docs",
    "repeated_contact",
    "compliance_issue",
    "custom_integration",
    "urgent_technical",
    "abusive_language",
    "restricted_topic",
]


class EscalationEvent(BaseModel):
    escalation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    ticket_id: str
    conversation_id: str
    reason_code: str
    urgency: Literal["low", "medium", "high", "urgent", "critical"] = "medium"
    customer_context: dict = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=_utcnow)


# ============================================================
# fte.metrics
# Agent performance and operational metrics
# ============================================================

class MetricEvent(BaseModel):
    metric_type: Literal["response_time", "sentiment", "escalation", "resolution"]
    value: float
    channel: Optional[str] = None
    labels: dict = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=_utcnow)


# ============================================================
# fte.dlq
# Dead-letter queue for messages that failed processing
# ============================================================

class DLQEvent(BaseModel):
    dlq_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    original_message_id: str
    channel: str
    error_type: str
    error_message: str
    original_payload: dict = Field(default_factory=dict)
    retry_count: int = 0
    timestamp: datetime = Field(default_factory=_utcnow)
