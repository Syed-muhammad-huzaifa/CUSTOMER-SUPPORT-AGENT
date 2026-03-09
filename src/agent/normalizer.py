"""
normalizer.py — Step 1 of the loop.

Converts raw input from any channel (email, whatsapp, web_form)
into a single unified InboundMessage dataclass.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
import uuid


@dataclass
class InboundMessage:
    """Canonical, channel-agnostic message used everywhere downstream."""
    message_id: str
    channel: str                        # email | whatsapp | web_form
    customer_id: str                    # email or phone — primary key
    content: str                        # cleaned text body
    subject: Optional[str]             # email / web_form only
    display_name: Optional[str]
    received_at: str                    # ISO-8601
    raw: dict = field(default_factory=dict)   # original payload kept for audit


def normalize(raw: dict) -> InboundMessage:
    """
    Entry point. Pass raw channel payload → get InboundMessage back.

    Expected raw keys per channel
    ─────────────────────────────
    email:
        channel, customer_email, subject, content
        Optional: display_name

    whatsapp:
        channel, customer_phone, content
        Optional: display_name

    web_form:
        channel, customer_email, subject, content
        Optional: display_name
    """
    channel = raw.get("channel", "").lower().strip()

    if channel == "email":
        return _from_email(raw)
    elif channel == "whatsapp":
        return _from_whatsapp(raw)
    elif channel == "web_form":
        return _from_web_form(raw)
    else:
        raise ValueError(f"Unknown channel: '{channel}'. Expected email | whatsapp | web_form")


# ── private helpers ───────────────────────────────────────────────────────────

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clean(text: str) -> str:
    """Strip leading/trailing whitespace; collapse internal blank lines."""
    if not text:
        return ""
    lines = text.splitlines()
    cleaned = "\n".join(line.rstrip() for line in lines)
    return cleaned.strip()


def _from_email(raw: dict) -> InboundMessage:
    email = raw.get("customer_email", "").strip().lower()
    if not email:
        raise ValueError("email channel requires 'customer_email'")

    return InboundMessage(
        message_id=str(uuid.uuid4()),
        channel="email",
        customer_id=email,
        content=_clean(raw.get("content", "")),
        subject=raw.get("subject", "").strip() or None,
        display_name=raw.get("display_name"),
        received_at=raw.get("received_at", _now_iso()),
        raw=raw,
    )


def _from_whatsapp(raw: dict) -> InboundMessage:
    phone = raw.get("customer_phone", "").strip()
    if not phone:
        raise ValueError("whatsapp channel requires 'customer_phone'")

    # Accept either display_name or customer_name (common WhatsApp webhook field)
    name = raw.get("display_name") or raw.get("customer_name")

    return InboundMessage(
        message_id=str(uuid.uuid4()),
        channel="whatsapp",
        customer_id=phone,
        content=_clean(raw.get("content", "")),
        subject=None,                   # WhatsApp has no subject
        display_name=name,
        received_at=raw.get("received_at", _now_iso()),
        raw=raw,
    )


def _from_web_form(raw: dict) -> InboundMessage:
    email = raw.get("customer_email", "").strip().lower()
    if not email:
        raise ValueError("web_form channel requires 'customer_email'")

    return InboundMessage(
        message_id=str(uuid.uuid4()),
        channel="web_form",
        customer_id=email,
        content=_clean(raw.get("content", "")),
        subject=raw.get("subject", "").strip() or None,
        display_name=raw.get("display_name"),
        received_at=raw.get("received_at", _now_iso()),
        raw=raw,
    )
