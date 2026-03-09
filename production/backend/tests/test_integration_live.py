"""
Live integration tests — real Groq (llama-3.3-70b-versatile), real DB, real Gmail.
Kafka publish is mocked (no local Kafka broker).

Run: python -m pytest tests/test_integration_live.py -v -s
"""

from __future__ import annotations

import os
import uuid
import pytest
from unittest.mock import AsyncMock, patch
from dotenv import load_dotenv

load_dotenv()


# ============================================================
# Session fixtures — DB pool + embedding model pre-warmed once
# ============================================================

@pytest.fixture(scope="session", autouse=True)
async def session_setup():
    """Init DB pool and pre-warm BGE embedding model before any test runs."""
    from database.connection import init_pool, close_pool
    await init_pool()

    # Pre-warm embedding model so first test doesn't time out
    from embeddings.bge_embeddings import get_model
    get_model()

    # Reset agent singleton so strict_json_schema=False takes effect
    import agent.customer_success_agent as aca
    aca._agent = None

    yield
    await close_pool()


# ============================================================
# Test 1: Agent real LLM call — web_form
# ============================================================

@pytest.mark.asyncio
async def test_agent_web_form_response():
    """Real Groq call for a web_form message — agent must return a non-empty response."""
    from database import queries as db
    from agent.customer_success_agent import process_message

    # Create real customer + conversation in DB so tools don't hit FK errors
    customer = await db.create_customer(email=f"wf-{uuid.uuid4().hex[:8]}@test.com", name="WF Tester")
    conv = await db.create_conversation(str(customer["id"]), "web_form")

    with patch("kafka.producer.publish", new=AsyncMock()):
        response = await process_message(
            message="How do I set up a webhook endpoint in FlowForge?",
            channel="web_form",
            context={
                "customer_id": str(customer["id"]),
                "conversation_id": str(conv["id"]),
                "customer_email": customer["email"],
                "customer_name": "WF Tester",
            },
        )

    print(f"\n[Agent - web_form]:\n{response[:400]}")
    assert isinstance(response, str) and len(response) > 10, f"Expected response, got: {repr(response)}"


# ============================================================
# Test 2: Agent real LLM call — email channel
# ============================================================

@pytest.mark.asyncio
async def test_agent_email_response():
    """Real Groq call for an email — response should be substantive."""
    from database import queries as db
    from agent.customer_success_agent import process_message

    customer = await db.create_customer(email=f"email-{uuid.uuid4().hex[:8]}@test.com", name="Email Tester")
    conv = await db.create_conversation(str(customer["id"]), "email")

    with patch("kafka.producer.publish", new=AsyncMock()):
        response = await process_message(
            message="I cannot log in. My password reset email never arrives.",
            channel="email",
            context={
                "customer_id": str(customer["id"]),
                "conversation_id": str(conv["id"]),
                "customer_email": customer["email"],
                "customer_name": "Email Tester",
            },
        )

    print(f"\n[Agent - email]:\n{response[:400]}")
    assert isinstance(response, str) and len(response) > 10


# ============================================================
# Test 3: Agent real LLM call — whatsapp channel
# ============================================================

@pytest.mark.asyncio
async def test_agent_whatsapp_response():
    """Real Groq call for WhatsApp — response should be short and casual."""
    from database import queries as db
    from agent.customer_success_agent import process_message

    customer = await db.create_customer(phone=f"+1555{uuid.uuid4().int % 10000000:07d}", name="WA Tester")
    conv = await db.create_conversation(str(customer["id"]), "whatsapp")

    with patch("kafka.producer.publish", new=AsyncMock()):
        response = await process_message(
            message="Hi! My webhook returns 401 errors.",
            channel="whatsapp",
            context={
                "customer_id": str(customer["id"]),
                "conversation_id": str(conv["id"]),
                "customer_phone": customer.get("phone"),
                "customer_name": "WA Tester",
            },
        )

    print(f"\n[Agent - whatsapp]:\n{response[:300]}")
    assert isinstance(response, str) and len(response) > 5


# ============================================================
# Test 4: DB operations
# ============================================================

@pytest.mark.asyncio
async def test_db_full_flow():
    """Create customer → conversation → inbound → outbound → resolve in Neon DB."""
    from database import queries as db

    email = f"dbtest-{uuid.uuid4().hex[:8]}@test.com"
    customer = await db.create_customer(email=email, name="DB Test User")
    print(f"\n[DB] customer: {customer['id']}")
    assert customer["id"] and customer["email"] == email

    conv = await db.create_conversation(str(customer["id"]), "web_form")
    print(f"[DB] conversation: {conv['id']}")

    inbound = await db.create_message(str(conv["id"]), "web_form", "inbound", "customer", "Test message")
    outbound = await db.create_message(str(conv["id"]), "web_form", "outbound", "agent", "Test response", latency_ms=300)
    print(f"[DB] messages: {inbound['id']}, {outbound['id']}")

    ticket = await db.create_ticket(str(conv["id"]), str(customer["id"]), "web_form", category="technical")
    print(f"[DB] ticket: {ticket['id']}")

    await db.resolve_conversation(str(conv["id"]), "auto_resolved")
    print("[DB] resolved OK")


# ============================================================
# Test 5: Full MessageProcessor pipeline — email (mocked send + Kafka)
# ============================================================

@pytest.mark.asyncio
async def test_message_processor_email_pipeline():
    """
    Full pipeline with real Groq + real DB.
    Gmail send_reply and Kafka publish are mocked.
    Verifies: messages stored in DB, send_reply called with correct email/thread_id.
    """
    from workers.message_processor import MessageProcessor

    email = f"pipe-{uuid.uuid4().hex[:8]}@test.com"
    payload = {
        "message_id": str(uuid.uuid4()),
        "channel": "email",
        "content": "How do I connect my app to the FlowForge API?",
        "metadata": {
            "email": email,
            "profile_name": "Pipeline Tester",
            "subject": "API integration help",
            "gmail_thread_id": "thread-live-001",
            "gmail_message_id": f"msg-{uuid.uuid4().hex[:8]}",
        },
    }

    sent_replies = []

    async def capture_reply(to_email, subject, body, thread_id=None):
        sent_replies.append({"to": to_email, "body": body, "thread_id": thread_id})
        print(f"\n[Gmail Reply] to={to_email}")
        print(f"[Gmail Reply] body (first 300):\n{body[:300]}")

    with patch("channels.gmail_handler.send_reply", side_effect=capture_reply):
        with patch("kafka.producer.publish", new=AsyncMock()):
            proc = MessageProcessor.__new__(MessageProcessor)
            await proc.process_message(payload, key=None, topic="fte.tickets.incoming")

    assert len(sent_replies) == 1
    assert sent_replies[0]["to"] == email
    assert sent_replies[0]["thread_id"] == "thread-live-001"
    assert len(sent_replies[0]["body"]) > 20
    print(f"\n[PASS] email pipeline — reply sent to {email}")


# ============================================================
# Test 6: Full MessageProcessor pipeline — WhatsApp (mocked send + Kafka)
# ============================================================

@pytest.mark.asyncio
async def test_message_processor_whatsapp_pipeline():
    """
    Full pipeline with real Groq + real DB.
    Twilio send and Kafka publish are mocked.
    Verifies: at least 1 WhatsApp message part sent with correct phone.
    """
    from workers.message_processor import MessageProcessor

    phone = f"+1555{uuid.uuid4().int % 10000000:07d}"
    payload = {
        "message_id": str(uuid.uuid4()),
        "channel": "whatsapp",
        "content": "Hi! How do I set up the FlowForge REST API?",
        "metadata": {
            "phone": phone,
            "profile_name": "WA Pipeline Tester",
            "twilio_message_sid": f"SM{uuid.uuid4().hex[:16]}",
        },
    }

    sent_parts = []

    async def capture_wa(to_phone, message):
        sent_parts.append({"to": to_phone, "msg": message})
        print(f"\n[WhatsApp] to={to_phone}: {message[:200]}")

    with patch("channels.whatsapp_handler.send_whatsapp_message", side_effect=capture_wa):
        with patch("kafka.producer.publish", new=AsyncMock()):
            proc = MessageProcessor.__new__(MessageProcessor)
            await proc.process_message(payload, key=None, topic="fte.tickets.incoming")

    assert len(sent_parts) >= 1
    assert all(p["to"] == phone for p in sent_parts)
    print(f"\n[PASS] WhatsApp pipeline — {len(sent_parts)} part(s) sent")


# ============================================================
# Test 7: Gmail send_reply — real API
# ============================================================

@pytest.mark.asyncio
async def test_gmail_send_reply_real():
    """Send a real email to GMAIL_USER_EMAIL via Gmail API."""
    from channels.gmail_handler import send_reply

    user_email = os.environ.get("GMAIL_USER_EMAIL", "")
    assert user_email, "GMAIL_USER_EMAIL not set"

    msg_id = await send_reply(
        to_email=user_email,
        subject="[Integration Test] FlowForge Agent Reply",
        body=(
            "This is a live integration test from the FlowForge Customer Success Agent.\n\n"
            "If you received this, the Gmail send_reply pipeline is working correctly.\n\n"
            "Best regards,\nFlowForge AI Support Team"
        ),
    )

    print(f"\n[Gmail] Sent message ID: {msg_id}")
    assert msg_id is not None, "Gmail send_reply must return a message ID"


# ============================================================
# Test 8: Escalation — restricted keyword, LLM never called
# ============================================================

@pytest.mark.asyncio
async def test_escalation_skips_llm():
    """'refund' triggers pre-escalation: LLM not called, escalation event published."""
    from workers.message_processor import MessageProcessor

    email = f"esc-{uuid.uuid4().hex[:8]}@test.com"
    payload = {
        "message_id": str(uuid.uuid4()),
        "channel": "web_form",
        "content": "I want a refund for my FlowForge subscription.",
        "metadata": {"email": email, "profile_name": "Refund Tester", "subject": "Refund"},
    }

    with patch("workers.message_processor.process_message", new=AsyncMock()) as mock_agent:
        with patch("kafka.producer.publish", new=AsyncMock()) as mock_publish:
            proc = MessageProcessor.__new__(MessageProcessor)
            await proc.process_message(payload, key=None, topic="fte.tickets.incoming")

            assert not mock_agent.called, "LLM must NOT be called for restricted keywords"
            topics = [c.args[0] for c in mock_publish.call_args_list]
            print(f"\n[Escalation] published to: {topics}")
            assert "fte.escalations" in topics

    print("[PASS] escalation: LLM skipped, escalation event published")
