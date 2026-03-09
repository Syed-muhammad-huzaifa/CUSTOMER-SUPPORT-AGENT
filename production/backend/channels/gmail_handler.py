"""
Gmail channel handler.
Inbound:  Gmail Pub/Sub notification → fetch message → normalize → publish to fte.tickets.incoming
Outbound: Worker calls send_reply() with thread_id for continuity.

Formatting rules (enforced by send_response agent tool + formatters.py):
  - Formal tone, 100-500 words, greeting + signature
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
from typing import Optional
import structlog

from kafka.producer import publish
from kafka.topics import TOPIC_INBOUND
from kafka.schemas import InboundMessage, InboundMessageMetadata

logger = structlog.get_logger(__name__)


def _get_service():
    """Build Gmail API service from saved credentials file."""
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    creds_path = os.environ.get("GMAIL_CREDENTIALS_FILE")
    if not creds_path or not os.path.exists(creds_path):
        raise RuntimeError(f"GMAIL_CREDENTIALS_FILE not found: {creds_path}")

    creds = Credentials.from_authorized_user_file(creds_path)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())

    return build("gmail", "v1", credentials=creds)


def validate_pubsub_message(request_body: dict) -> bool:
    return "message" in request_body and "data" in request_body.get("message", {})


def decode_pubsub_data(data_b64: str) -> dict:
    decoded = base64.b64decode(data_b64 + "==").decode("utf-8")
    return json.loads(decoded)


def _extract_email_address(from_header: str) -> str:
    match = re.search(r"<(.+?)>", from_header)
    return match.group(1) if match else from_header


def _strip_html(html: str) -> str:
    """Minimal HTML→plaintext: strip tags, decode common entities."""
    text = re.sub(r"<br\s*/?>", "\n", html, flags=re.IGNORECASE)
    text = re.sub(r"<p[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _extract_body(payload: dict) -> str:
    """
    Extract plain text body from Gmail message payload.
    Falls back to HTML→plaintext stripping for HTML-only emails so they
    are never silently dropped.
    """
    html_fallback = ""

    def _recurse(part: dict) -> str:
        nonlocal html_fallback
        mime = part.get("mimeType", "")
        data = part.get("body", {}).get("data", "")

        if mime == "text/plain" and data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        if mime == "text/html" and data:
            html_fallback = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        for sub in part.get("parts", []):
            result = _recurse(sub)
            if result:
                return result
        return ""

    text = _recurse(payload)
    if text.strip():
        return text
    if html_fallback:
        return _strip_html(html_fallback)
    return ""


async def handle_gmail_webhook(request_body: dict) -> dict:
    """
    Process Gmail Pub/Sub webhook.
    Fetches new messages, normalizes them, and publishes to fte.tickets.incoming.
    Returns immediately — actual processing done by Worker.
    """
    if not validate_pubsub_message(request_body):
        logger.warning("invalid_pubsub_message")
        return {"status": "invalid"}

    try:
        notification_data = decode_pubsub_data(request_body["message"]["data"])
    except Exception:
        return {"status": "decode_error"}

    history_id = notification_data.get("historyId")
    if not history_id:
        return {"status": "ignored", "reason": "no_history_id"}

    user_email = os.environ.get("GMAIL_USER_EMAIL", "")
    new_messages = await _fetch_new_messages(str(history_id))

    if not new_messages:
        return {"status": "ignored", "reason": "no_new_messages"}

    published = 0
    for email_data in new_messages:
        sender_email = email_data["customer_email"]
        if user_email and sender_email.lower() == user_email.lower():
            continue  # Skip own sent emails

        event = InboundMessage(
            channel="email",
            content=email_data["body"],
            metadata=InboundMessageMetadata(
                email=sender_email,
                subject=email_data.get("subject", ""),
                profile_name=email_data.get("sender_name", ""),
                gmail_message_id=email_data["message_id"],
                gmail_thread_id=email_data.get("thread_id"),
            ),
        )
        try:
            await publish(TOPIC_INBOUND, event, key=sender_email)
            published += 1
            logger.info("gmail_event_published",
                        msg_id=email_data["message_id"],
                        from_email=sender_email)
        except Exception as exc:
            logger.error("gmail_publish_failed", error=str(exc))

    return {"status": "ok", "published": published}


def _fetch_messages_sync() -> list[dict]:
    """
    Fetch unread INBOX messages synchronously (runs in thread executor).
    Returns raw message dicts: {message_id, customer_email, sender_name, subject, body, thread_id}.
    Dedup against DB is done after, in the async caller.
    """
    service = _get_service()
    result = service.users().messages().list(
        userId="me",
        q="is:unread in:INBOX category:primary",
        maxResults=10,
    ).execute()

    raw_msgs = result.get("messages", [])
    messages = []

    for m in raw_msgs:
        msg_id = m["id"]

        try:
            msg = service.users().messages().get(
                userId="me", id=msg_id, format="full"
            ).execute()
        except Exception:
            continue

        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        customer_email = _extract_email_address(headers.get("From", ""))
        sender_raw = headers.get("From", "")
        sender_name = sender_raw.split("<")[0].strip().strip('"') if "<" in sender_raw else customer_email
        body = _extract_body(msg["payload"])

        # Mark as read immediately — prevents duplicate processing on next webhook
        try:
            service.users().messages().modify(
                userId="me", id=msg_id,
                body={"removeLabelIds": ["UNREAD"]}
            ).execute()
        except Exception:
            pass

        if not body.strip():
            continue  # Skip emails with no extractable text (already marked read)

        messages.append({
            "message_id": msg_id,
            "customer_email": customer_email,
            "sender_name": sender_name,
            "subject": headers.get("Subject", ""),
            "body": body,
            "thread_id": msg.get("threadId"),
        })

    return messages


async def _fetch_new_messages(history_id: str) -> list[dict]:
    """
    Fetch unread INBOX messages. Runs blocking Gmail API calls in a thread executor
    to avoid blocking the async event loop. Deduplicates via channel_message_id in DB.
    """
    from database import queries as db

    try:
        loop = asyncio.get_event_loop()
        raw_messages = await loop.run_in_executor(None, _fetch_messages_sync)
    except Exception as exc:
        logger.error("gmail_fetch_failed", history_id=history_id, error=str(exc))
        return []

    # Async dedup check against DB (must happen outside the executor)
    messages = []
    for email_data in raw_messages:
        msg_id = email_data["message_id"]
        if await db.message_exists_by_channel_id(msg_id):
            logger.info("gmail_dedup_skipped", msg_id=msg_id)
            continue
        messages.append(email_data)

    return messages


async def send_reply(
    to_email: str,
    subject: str,
    body: str,
    thread_id: Optional[str] = None,
) -> Optional[str]:
    """
    Send email reply via Gmail API with retry (3 attempts, exponential backoff).
    Preserves thread continuity via thread_id.
    Called by the Worker after agent generates a response.
    """
    import email.mime.text

    def _do_send() -> str:
        """Synchronous Gmail send — runs in thread executor."""
        service = _get_service()
        mime_msg = email.mime.text.MIMEText(body)
        mime_msg["to"] = to_email
        mime_msg["subject"] = f"Re: {subject}" if not subject.startswith("Re:") else subject
        raw = base64.urlsafe_b64encode(mime_msg.as_bytes()).decode("utf-8")
        send_request: dict = {"raw": raw}
        if thread_id:
            send_request["threadId"] = thread_id
        result = service.users().messages().send(userId="me", body=send_request).execute()
        return result["id"]

    loop = asyncio.get_event_loop()
    last_exc: Optional[Exception] = None

    for attempt in range(3):
        try:
            msg_id = await loop.run_in_executor(None, _do_send)
            logger.info("gmail_reply_sent", to=to_email, message_id=msg_id, attempt=attempt + 1)
            return msg_id

        except Exception as exc:
            last_exc = exc
            # Detect rate limit (HTTP 429) — needs a much longer wait than other errors
            error_str = str(exc).lower()
            is_rate_limit = "429" in error_str or "rate limit" in error_str or "quota" in error_str
            if attempt < 2:
                wait = 60 if is_rate_limit else 2 ** attempt  # 60s for quota, 1s/2s otherwise
                logger.warning("gmail_send_retry", to=to_email, attempt=attempt + 1,
                               wait_s=wait, rate_limited=is_rate_limit, error=str(exc))
                await asyncio.sleep(wait)

    logger.error("gmail_send_failed_all_attempts", to=to_email, error=str(last_exc))
    return None
