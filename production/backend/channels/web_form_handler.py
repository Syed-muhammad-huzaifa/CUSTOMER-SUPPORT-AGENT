"""
Web form channel handler.
Inbound:  POST /support/submit → validate → create ticket stub → publish to fte.tickets.incoming
Outbound: Worker stores response; GET /support/ticket/{id} returns it.

Formatting rules (enforced by send_response agent tool + formatters.py):
  - Semi-formal, ≤300 words, support contact footer
"""

from __future__ import annotations

import structlog

from kafka.producer import publish
from kafka.topics import TOPIC_INBOUND
from kafka.schemas import InboundMessage, InboundMessageMetadata
from database import queries as db

logger = structlog.get_logger(__name__)


async def handle_web_form_submission(submission) -> dict:
    """
    Process a web form submission:
    1. Identify or create customer
    2. Create conversation + ticket stub in Postgres
    3. Publish normalized event to fte.tickets.incoming (worker stores inbound message)
    4. Return ticket_id for polling

    Args:
        submission: SupportFormSubmission with name, email, subject, message, category

    Returns:
        dict with ticket_id, conversation_id, status="queued"
    """
    # Step 1: Identify or create customer
    customer = await db.get_customer_by_email(submission.email)
    if not customer:
        customer = await db.create_customer(
            email=submission.email,
            name=submission.name,
        )
    customer_id = str(customer["id"])

    # Store WhatsApp number as an identifier for cross-channel lookup
    if submission.whatsapp:
        import re as _re
        wa_number = _re.sub(r"[^\d+]", "", submission.whatsapp.strip())
        if not wa_number.startswith("+"):
            wa_number = "+" + wa_number
        try:
            await db.add_customer_identifier(
                customer_id=customer_id,
                identifier_type="whatsapp",
                identifier_value=wa_number,
            )
            logger.info("whatsapp_identifier_stored", customer_id=customer_id)
        except Exception:
            pass  # Ignore duplicate identifier errors

    # Step 2: Create conversation
    conversation = await db.create_conversation(
        customer_id=customer_id,
        initial_channel="web_form",
        metadata={"subject": submission.subject, "category": submission.category},
    )
    conversation_id = str(conversation["id"])

    # Step 3: Create ticket stub
    ticket = await db.create_ticket(
        conversation_id=conversation_id,
        customer_id=customer_id,
        source_channel="web_form",
        category=submission.category,
        priority="medium",
    )
    ticket_id = str(ticket["id"])

    # Step 4: Publish normalized event to Kafka
    # NOTE: message_processor.py stores the inbound message — do NOT write it here
    full_message = f"{submission.subject}: {submission.message}"
    event = InboundMessage(
        channel="web_form",
        content=full_message,
        metadata=InboundMessageMetadata(
            email=submission.email,
            subject=submission.subject,
            profile_name=submission.name,
            conversation_id=conversation_id,  # Worker reuses this conversation
        ),
    )

    try:
        await publish(TOPIC_INBOUND, event, key=submission.email)
        logger.info("web_form_event_published",
                    ticket_id=ticket_id,
                    customer_id=customer_id)
    except Exception as exc:
        logger.error("web_form_publish_failed", ticket_id=ticket_id, error=str(exc))

    return {
        "ticket_id": ticket_id,
        "conversation_id": conversation_id,
        "status": "queued",
        "message": "Your request has been received. Use ticket_id to check status.",
    }


async def get_ticket_response(ticket_id: str) -> dict:
    """
    Retrieve the agent's response for a submitted ticket.
    Called by GET /support/ticket/{id}.
    """
    ticket = await db.get_ticket_with_messages(ticket_id)
    if not ticket:
        return {"error": "ticket_not_found"}

    outbound = [m for m in ticket.get("messages", []) if m["direction"] == "outbound"]
    response_text = outbound[-1]["content"] if outbound else None

    return {
        "ticket_id": ticket_id,
        "status": ticket["status"],
        "response": response_text,
        "pending": response_text is None,
    }
