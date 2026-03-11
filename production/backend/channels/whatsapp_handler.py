"""
WhatsApp channel handler (Twilio Business API).
Inbound:  Twilio webhook → validate → parse → normalize → publish to fte.tickets.incoming
Outbound: Worker calls send_whatsapp_message() after agent generates response.

Burst merging: collects messages within BURST_WINDOW_SECONDS before publishing,
to merge rapid-fire messages from the same user into one ticket.

Formatting rules (enforced by send_response agent tool + formatters.py):
  - Casual tone, <280 chars per message, split long responses
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import os
import re
import time
from collections import defaultdict
from typing import Optional
import structlog

from kafka.producer import publish
from kafka.topics import TOPIC_INBOUND
from kafka.schemas import InboundMessage, InboundMessageMetadata

logger = structlog.get_logger(__name__)

# Burst buffer: phone → list of {text, timestamp, message_sid, profile_name}
_message_buffer: dict[str, list] = defaultdict(list)
_burst_tasks: dict[str, asyncio.Task] = {}

BURST_WINDOW_SECONDS = int(os.environ.get("WHATSAPP_BURST_WINDOW_SECONDS", 10))


def validate_twilio_signature(
    signature: str,
    url: str,
    params: dict,
    auth_token: str,
) -> bool:
    """Verify X-Twilio-Signature to ensure webhook is from Twilio."""
    s = url
    for key in sorted(params.keys()):
        s += key + params[key]

    computed = hmac.new(
        auth_token.encode("utf-8"),
        s.encode("utf-8"),
        hashlib.sha1,
    ).digest()
    expected = base64.b64encode(computed).decode()
    return hmac.compare_digest(signature, expected)


def parse_twilio_form(form_data: dict) -> dict:
    """
    Parse Twilio WhatsApp webhook form data.
    Returns: {from_phone, body, message_sid, profile_name}
    """
    from_raw = form_data.get("From", "")
    phone = from_raw.replace("whatsapp:", "").strip()
    return {
        "from_phone": _normalize_phone(phone),
        "body": form_data.get("Body", "").strip(),
        "message_sid": form_data.get("MessageSid", ""),
        "profile_name": form_data.get("ProfileName", ""),
    }


def _normalize_phone(phone: str) -> str:
    """Normalize phone to E.164 format."""
    digits = re.sub(r"[^\d+]", "", phone)
    if not digits.startswith("+"):
        digits = "+" + digits
    return digits


async def handle_whatsapp_webhook(form_data: dict) -> dict:
    """
    Handle incoming WhatsApp message webhook.
    Buffers messages for BURST_WINDOW_SECONDS, then publishes merged event
    to fte.tickets.incoming. Returns immediately.
    """
    parsed = parse_twilio_form(form_data)
    phone = parsed["from_phone"]
    body = parsed["body"]

    if not body:
        return {"status": "ignored", "reason": "empty_body"}

    _message_buffer[phone].append({
        "text": body,
        "timestamp": time.time(),
        "message_sid": parsed["message_sid"],
        "profile_name": parsed["profile_name"],
    })

    # Cancel existing burst timer and reset
    if phone in _burst_tasks and not _burst_tasks[phone].done():
        _burst_tasks[phone].cancel()

    _burst_tasks[phone] = asyncio.create_task(_publish_after_burst(phone))
    return {"status": "queued"}


async def _publish_after_burst(phone: str) -> None:
    """Wait for burst window, then publish merged message to Kafka."""
    await asyncio.sleep(BURST_WINDOW_SECONDS)

    messages = _message_buffer.pop(phone, [])
    if not messages:
        return

    merged_text = " ".join(m["text"] for m in messages)
    profile_name = messages[-1].get("profile_name", "")
    message_sid = messages[-1].get("message_sid", "")

    logger.info(
        "whatsapp_burst_merged",
        phone=phone[:8] + "***",
        message_count=len(messages),
    )

    event = InboundMessage(
        channel="whatsapp",
        content=merged_text,
        metadata=InboundMessageMetadata(
            phone=phone,
            profile_name=profile_name,
            twilio_message_sid=message_sid,
        ),
    )

    try:
        await publish(TOPIC_INBOUND, event, key=phone)
        logger.info("whatsapp_event_published", phone=phone[:8] + "***")
    except Exception as exc:
        logger.error("whatsapp_publish_failed", error=str(exc))


async def flush_burst_buffer() -> None:
    """
    Flush all pending burst buffer messages on shutdown.
    Call from the worker's shutdown handler to avoid losing buffered messages.
    """
    phones = list(_message_buffer.keys())
    for phone in phones:
        # Cancel the scheduled burst task
        if phone in _burst_tasks and not _burst_tasks[phone].done():
            _burst_tasks[phone].cancel()
        messages = _message_buffer.pop(phone, [])
        if not messages:
            continue
        logger.info("whatsapp_flush_on_shutdown", phone=phone[:8] + "***", count=len(messages))
        merged_text = " ".join(m["text"] for m in messages)
        profile_name = messages[-1].get("profile_name", "")
        message_sid = messages[-1].get("message_sid", "")
        event = InboundMessage(
            channel="whatsapp",
            content=merged_text,
            metadata=InboundMessageMetadata(
                phone=phone,
                profile_name=profile_name,
                twilio_message_sid=message_sid,
            ),
        )
        try:
            await publish(TOPIC_INBOUND, event, key=phone)
        except Exception as exc:
            logger.error("whatsapp_flush_publish_failed", phone=phone[:8] + "***", error=str(exc))


async def send_whatsapp_message(to_phone: str, message: str) -> Optional[str]:
    """
    Send a WhatsApp message via Twilio API with retry (3 attempts, exponential backoff).
    Called by the Worker after agent generates a response.
    For long responses, formatters.py splits into parts — call this per part.
    Returns message SID on success, None if all retries fail.
    """
    from twilio.rest import Client

    account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_number = os.environ.get("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    if not from_number.startswith("whatsapp:"):
        from_number = f"whatsapp:{from_number}"

    if not account_sid or not auth_token:
        logger.error("twilio_credentials_not_configured")
        return None

    to_whatsapp = f"whatsapp:{to_phone}" if not to_phone.startswith("whatsapp:") else to_phone
    last_exc: Optional[Exception] = None

    for attempt in range(3):
        try:
            client = Client(account_sid, auth_token)
            msg = client.messages.create(
                from_=from_number,
                to=to_whatsapp,
                body=message,
            )
            logger.info("whatsapp_sent", to=to_phone[:8] + "***", sid=msg.sid, attempt=attempt + 1)
            return msg.sid

        except Exception as exc:
            last_exc = exc
            if attempt < 2:
                wait = 2 ** attempt  # 1s, 2s
                logger.warning("whatsapp_send_retry", to=to_phone[:8] + "***", attempt=attempt + 1, wait_s=wait, error=str(exc))
                await asyncio.sleep(wait)

    logger.error("whatsapp_send_failed_all_attempts", to=to_phone[:8] + "***", error=str(last_exc))
    return None
