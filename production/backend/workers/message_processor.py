"""
Kafka consumer worker — Processing Layer.

Consumes from fte.tickets.incoming:
  1. Resolve customer identity (email/phone → customers table)
  2. Get or create conversation (last 24h reuse)
  3. Store inbound message → messages table
  4. Load conversation history
  5. Run AI Agent with history + context
  6. Store outbound message + latency
  7. Send response via correct channel handler
  8. Publish metrics event → fte.metrics
  9. On failure: send apology reply + publish to fte.escalations + fte.dlq

Handles at-least-once delivery (manual Kafka offset commit).
"""

from __future__ import annotations

import asyncio
import signal
import os
import time
from typing import Optional
import structlog

from kafka.consumer import BaseConsumer
from kafka.producer import publish
from kafka.topics import TOPIC_INBOUND, TOPIC_ESCALATIONS, TOPIC_METRICS, TOPIC_DLQ
from kafka.schemas import EscalationEvent, MetricEvent, DLQEvent
from database import queries as db
from agent.customer_success_agent import process_message
from agent.formatters import analyze_sentiment, check_escalation, format_for_channel


logger = structlog.get_logger(__name__)

# APOLOGY_RESPONSES — raw body text only.
# Formatter (format_for_channel) adds greeting, signature, and footer.
# DO NOT add "Need more help?" or "Best regards" here — formatter handles those.
APOLOGY_RESPONSES = {
    "email": (
        "Thank you for reaching out to FlowForge Support. We've received your message "
        "and our specialist team will follow up with you within 2-4 hours."
    ),
    "whatsapp": (
        "We received your message and our support team will follow up within 2-4 hours."
    ),
    "web_form": (
        "Thank you for contacting FlowForge support. We've received your request "
        "and a support agent will follow up within 2-4 hours."
    ),
}


class MessageProcessor(BaseConsumer):
    """
    Processes inbound customer messages from fte.tickets.incoming.
    Runs the full agent pipeline and delivers responses via channel handlers.
    """

    def __init__(self):
        super().__init__(
            topics=[TOPIC_INBOUND],
            group_id=os.environ.get("KAFKA_CONSUMER_GROUP", "agent-workers"),
        )

    async def process_message(
        self,
        payload: dict,
        key: Optional[bytes],
        topic: str,
    ) -> None:
        """
        Full processing pipeline for one inbound message event.
        Steps 1-9 per architecture spec.
        """
        import uuid as _uuid
        message_id = payload.get("message_id", "unknown")
        channel = payload.get("channel", "web_form")
        content = payload.get("content", "")
        content = content[:8000]  # Fix 6: Prevent token overflow from very long messages
        metadata = payload.get("metadata", {})

        logger.info("processing_inbound", message_id=message_id, channel=channel)
        start = time.monotonic()
        reply_sent = False  # Initialized here so the except block can always read it

        try:
            # Dedup check — skip if this channel message was already processed
            gmail_message_id = metadata.get("gmail_message_id") or metadata.get("twilio_message_sid")
            if gmail_message_id and await db.message_exists_by_channel_id(gmail_message_id):
                logger.info("duplicate_message_skipped", channel_message_id=gmail_message_id)
                return

            # Step 1: Resolve customer identity (cross-channel)
            # Priority: email → phone (customers table) → whatsapp (customer_identifiers)
            email = metadata.get("email")
            phone = metadata.get("phone")
            profile_name = metadata.get("profile_name", "")

            customer = None
            if email:
                customer = await db.get_customer_by_email(email)
            if not customer and phone:
                customer = await db.get_customer_by_phone(phone)
                if not customer:
                    # Try customer_identifiers table for WhatsApp number
                    customer = await db.get_customer_by_identifier("whatsapp", phone)
            if not customer:
                customer = await db.create_customer(
                    email=email,
                    phone=phone,
                    name=profile_name or email or phone,
                )
            customer_id = str(customer["id"])

            # Store WhatsApp number as identifier for future cross-channel lookups
            if channel == "whatsapp" and phone:
                try:
                    await db.add_customer_identifier(
                        customer_id=customer_id,
                        identifier_type="whatsapp",
                        identifier_value=phone,
                    )
                except Exception:
                    pass

            # Resolve the customer's email for reply (may come from customers table
            # even if message arrived via WhatsApp — enables email-first reply)
            customer_email = customer.get("email") or email

            # Step 2: Resolve conversation using priority order:
            #   1. web_form pre-created conversation_id (from web_form_handler)
            #   2. Gmail/WhatsApp thread ID (external_thread_id column)
            #   3. Create new conversation
            external_thread_id = (
                metadata.get("gmail_thread_id")
                or metadata.get("whatsapp_thread_id")
            )
            pre_created_conv_id = metadata.get("conversation_id")
            conversation = None

            if pre_created_conv_id:
                # web_form: conversation + ticket already created by web_form_handler
                from database.connection import get_pool
                pool = await get_pool()
                async with pool.acquire() as conn:
                    row = await conn.fetchrow(
                        "SELECT id, customer_id, initial_channel, started_at, status, external_thread_id FROM conversations WHERE id = $1",
                        _uuid.UUID(pre_created_conv_id),
                    )
                    conversation = dict(row) if row else None

            if not conversation and external_thread_id:
                conversation = await db.get_conversation_by_thread_id(external_thread_id)

            # Fix: WhatsApp has no thread ID — fall back to most recent active
            # conversation for this customer+channel within 24h so the agent
            # sees prior messages and can do proper back-and-forth.
            if not conversation and channel == "whatsapp" and customer_id:
                conversation = await db.get_active_conversation_for_customer(
                    customer_id, "whatsapp"
                )

            if conversation:
                # Reopen resolved conversations when customer replies
                if conversation.get("status") in ("resolved", "auto_resolved", "closed"):
                    await db.reopen_conversation(str(conversation["id"]))
                    logger.info("conversation_reopened", conversation_id=str(conversation["id"]))
            else:
                conversation = await db.create_conversation(
                    customer_id=customer_id,
                    initial_channel=channel,
                    metadata={"subject": metadata.get("subject", "")},
                    external_thread_id=external_thread_id,
                )
            conversation_id = str(conversation["id"])

            # Step 2b: Ensure ticket exists (web_form already created one;
            # email/whatsapp need one before pre-escalation can reference it)
            ticket_stub = await db.get_open_ticket_for_conversation(conversation_id)
            if not ticket_stub:
                ticket_stub = await db.create_ticket(
                    conversation_id=conversation_id,
                    customer_id=customer_id,
                    source_channel=channel,
                    priority="medium",
                )
            ticket_id = str(ticket_stub["id"])

            # Step 3: Store inbound message
            # For web_form, guard against at-least-once redelivery creating a duplicate
            # inbound message (no channel_message_id to dedup on, unlike Gmail/WhatsApp).
            should_store_inbound = True
            if channel == "web_form" and pre_created_conv_id:
                from database.connection import get_pool
                _pool = await get_pool()
                async with _pool.acquire() as _conn:
                    existing_inbound = await _conn.fetchval(
                        "SELECT id FROM messages WHERE conversation_id = $1 AND direction = 'inbound' LIMIT 1",
                        _uuid.UUID(conversation_id),
                    )
                if existing_inbound:
                    logger.info("web_form_inbound_dedup_skipped", conversation_id=conversation_id)
                    should_store_inbound = False

            if should_store_inbound:
                await db.create_message(
                    conversation_id=conversation_id,
                    channel=channel,
                    direction="inbound",
                    role="customer",
                    content=content,
                    channel_message_id=(
                        metadata.get("gmail_message_id")
                        or metadata.get("twilio_message_sid")
                    ),
                )

            # Step 5: Pre-escalation check (deterministic, before LLM)
            # Count existing messages so the overload rule (>10 msgs) can fire
            from database.connection import get_pool
            _pool = await get_pool()
            async with _pool.acquire() as _conn:
                conv_msg_count = await _conn.fetchval(
                    "SELECT COUNT(*) FROM messages WHERE conversation_id = $1",
                    _uuid.UUID(conversation_id),
                ) or 0

            sentiment = analyze_sentiment(content)
            escalation = check_escalation(content, sentiment, conversation_message_count=conv_msg_count)

            if escalation["should_escalate"]:
                raw_response = APOLOGY_RESPONSES.get(channel, APOLOGY_RESPONSES["web_form"])
                is_escalated = True
                logger.info("pre_escalation_triggered",
                            reason=escalation["reason_code"],
                            channel=channel)
            else:
                # Step 5b: Run AI Agent (retry logic is inside process_message)
                raw_response = await process_message(
                    message=content,
                    channel=channel,
                    context={
                        "customer_id": customer_id,
                        "conversation_id": conversation_id,
                        "customer_email": email,
                        "customer_phone": phone,
                        "customer_name": profile_name,
                    },
                )
                # Check if agent triggered escalation via the escalate_to_human tool
                from database.connection import get_pool as _get_pool
                _p = await _get_pool()
                async with _p.acquire() as _c:
                    conv_status = await _c.fetchval(
                        "SELECT status FROM conversations WHERE id = $1",
                        _uuid.UUID(conversation_id),
                    )
                is_escalated = (conv_status == "escalated")

            # Fix 12: Validate agent response — fall back to apology if empty
            if not raw_response or not raw_response.strip():
                logger.warning("empty_agent_response", message_id=message_id)
                raw_response = APOLOGY_RESPONSES.get(channel, APOLOGY_RESPONSES["web_form"])
                is_escalated = True

            # Step 6: Format response for channel
            formatted = format_for_channel(raw_response, channel, profile_name or None)
            formatted_response = formatted["formatted_response"]
            message_parts = formatted["message_parts"]

            # Step 6b: Store outbound message
            latency_ms = int((time.monotonic() - start) * 1000)
            await db.create_message(
                conversation_id=conversation_id,
                channel=channel,
                direction="outbound",
                role="agent",
                content=formatted_response,
                latency_ms=latency_ms,
            )

            # Step 7: Send response — email is always first priority
            # reply_sent gates the failure-path apology (initialized False above).
            await _send_via_channel(
                channel=channel,
                metadata=metadata,
                message_parts=message_parts,
                customer_email=customer_email,
            )
            reply_sent = True

            # Step 8: Publish metrics event
            metric = MetricEvent(
                metric_type="response_time",
                value=latency_ms / 1000.0,
                channel=channel,
                labels={"escalated": str(is_escalated)},
            )
            try:
                await publish(TOPIC_METRICS, metric)
            except Exception as exc:
                logger.warning("metrics_publish_failed", error=str(exc))

            # Update conversation status
            # Do NOT auto-resolve — keep conversation active so customer can reply.
            # Escalated conversations get flagged for human follow-up.
            if is_escalated:
                # Ensure ticket status is always synced (agent tool may have already done this,
                # but pre-escalation path and empty-response path also need it).
                try:
                    await db.update_ticket_status(ticket_id, "escalated")
                except Exception as exc:
                    logger.warning("escalate_ticket_failed", error=str(exc))

                # Only publish escalation event + update conversation for pre-escalation path.
                # Agent-triggered escalations already did both via escalate_to_human tool.
                if escalation["should_escalate"]:
                    urgency = escalation["urgency"]
                    try:
                        await db.escalate_conversation(conversation_id, escalated_to="support-queue")
                    except Exception as exc:
                        logger.warning("escalate_conversation_failed", error=str(exc))
                    escalation_event = EscalationEvent(
                        ticket_id=ticket_id,
                        conversation_id=conversation_id,
                        reason_code=escalation["reason_code"] or "empty_agent_response",
                        urgency=urgency,
                        customer_context={"email": email, "phone": phone, "channel": channel},
                    )
                    try:
                        await publish(TOPIC_ESCALATIONS, escalation_event, key=customer_id)
                    except Exception as exc:
                        logger.warning("escalation_publish_failed", error=str(exc))
            # else: leave conversation as 'active' — humans or timeout will resolve it

            logger.info(
                "message_processed",
                message_id=message_id,
                channel=channel,
                latency_ms=latency_ms,
                escalated=is_escalated,
            )

        except Exception as exc:
            logger.error(
                "message_processing_error",
                message_id=message_id,
                channel=channel,
                error=str(exc),
                exc_info=True,
            )

            # Step 9: Failure path — send apology + publish to DLQ
            # Only send apology if the real reply was NOT already delivered.
            # Avoids double-response when failure occurs after step 7 succeeds.
            if not reply_sent:
                try:
                    raw_apology = APOLOGY_RESPONSES.get(channel, APOLOGY_RESPONSES["web_form"])
                    apology_formatted = format_for_channel(raw_apology, channel, metadata.get("profile_name") or None)
                    fallback_email = metadata.get("email")
                    await _send_via_channel(
                        channel=channel,
                        metadata=metadata,
                        message_parts=apology_formatted["message_parts"],
                        customer_email=fallback_email,
                    )
                except Exception:
                    pass

            dlq_event = DLQEvent(
                original_message_id=message_id,
                channel=channel,
                error_type=type(exc).__name__,
                error_message=str(exc),
                original_payload=payload,
            )
            try:
                await publish(TOPIC_DLQ, dlq_event)
            except Exception:
                pass

            raise  # Re-raise so Kafka consumer commits and moves on


async def _send_via_channel(
    channel: str,
    metadata: dict,
    message_parts: list[str],
    customer_email: Optional[str] = None,
) -> None:
    """
    Dispatch formatted response to the customer.

    EMAIL IS ALWAYS FIRST PRIORITY across all channels:
    - If customer has an email on file → always reply via email
    - WhatsApp fallback only if no email available
    - web_form → email reply (customer provided email in form)
    - Response also stored in DB for ticket polling
    """
    from channels.gmail_handler import send_reply

    reply_email = customer_email or metadata.get("email")

    if channel == "email":
        subject = metadata.get("subject", "FlowForge Support")
        thread_id = metadata.get("gmail_thread_id")
        if reply_email and message_parts:
            sent_id = await send_reply(
                to_email=reply_email,
                subject=subject,
                body=message_parts[0],
                thread_id=thread_id,
            )
            if sent_id is None:
                raise RuntimeError(f"Gmail send_reply failed for {reply_email} after all retries")
            logger.info("email_reply_sent", to=reply_email)

    elif channel == "whatsapp":
        from channels.whatsapp_handler import send_whatsapp_message
        to_phone = metadata.get("phone", "")

        if reply_email and message_parts:
            # Customer has email on file → try email first (better experience)
            sent_id = await send_reply(
                to_email=reply_email,
                subject="Your FlowForge Support Request",
                body=message_parts[0],
                thread_id=None,
            )
            if sent_id is not None:
                logger.info("whatsapp_customer_email_reply_sent", to=reply_email)
            elif to_phone:
                # Gmail failed → fall back to WhatsApp so customer still gets a reply
                logger.warning("whatsapp_gmail_failed_falling_back", to=reply_email)
                last_sid = None
                for part in message_parts:
                    last_sid = await send_whatsapp_message(to_phone, part)
                if last_sid is None:
                    raise RuntimeError(f"WhatsApp fallback also failed for {to_phone[:8]}*** after all retries")
                logger.info("whatsapp_fallback_reply_sent", to=to_phone[:8] + "***")
            else:
                raise RuntimeError(f"Gmail failed and no WhatsApp phone available for customer {reply_email}")
        elif to_phone and message_parts:
            # No email → WhatsApp only
            last_sid = None
            for part in message_parts:
                last_sid = await send_whatsapp_message(to_phone, part)
            if last_sid is None:
                raise RuntimeError(f"WhatsApp send failed for {to_phone[:8]}*** after all retries")
            logger.info("whatsapp_reply_sent", to=to_phone[:8] + "***")

    elif channel == "web_form":
        # Web form always has email (required field)
        subject = metadata.get("subject", "Your FlowForge Support Request")
        if reply_email and message_parts:
            sent_id = await send_reply(
                to_email=reply_email,
                subject=f"Re: {subject}",
                body=message_parts[0],
                thread_id=None,
            )
            if sent_id is None:
                raise RuntimeError(f"Gmail send_reply failed for web_form customer {reply_email} after all retries")
            logger.info("web_form_email_reply_sent", to=reply_email)
        # Response also stored in DB → GET /support/ticket/{id} still works


async def main():
    """Entry point for the message processor worker."""
    processor = MessageProcessor()

    from database.connection import init_pool
    await init_pool()

    from kafka.producer import init_producer
    await init_producer()

    from embeddings.bge_embeddings import get_model
    get_model()

    # Fix 14: Auto-seed KB if empty (non-interactive, safe every startup)
    from database.seed_knowledge_base import auto_seed_if_empty
    await auto_seed_if_empty()

    # Fix 9: Expire conversations that have been inactive for 72+ hours
    try:
        from database import queries as db
        expired = await db.expire_stale_conversations(hours=72)
        if expired:
            logger.info("stale_conversations_expired_on_startup", count=expired)
    except Exception as exc:
        logger.warning("stale_expiry_startup_failed", error=str(exc))

    loop = asyncio.get_running_loop()
    stop = asyncio.Event()

    def handle_shutdown():
        logger.info("shutdown_signal_received")
        stop.set()

    loop.add_signal_handler(signal.SIGTERM, handle_shutdown)
    loop.add_signal_handler(signal.SIGINT, handle_shutdown)

    logger.info("message_processor_starting",
                topics=[TOPIC_INBOUND],
                group=os.environ.get("KAFKA_CONSUMER_GROUP", "agent-workers"))

    task = asyncio.create_task(processor.run())
    await stop.wait()

    logger.info("message_processor_stopping")

    # Fix 4: Flush WhatsApp burst buffer before shutdown to avoid losing buffered messages
    try:
        from channels.whatsapp_handler import flush_burst_buffer
        await flush_burst_buffer()
    except Exception as exc:
        logger.warning("whatsapp_flush_failed", error=str(exc))

    await processor.stop()
    task.cancel()


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    asyncio.run(main())
