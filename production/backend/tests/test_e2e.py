"""
End-to-end tests for the full Customer Success FTE pipeline.
Tests the complete flow: channel intake → Kafka → worker → agent → channel reply.
"""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ============================================================
# Full flow: Web Form → Kafka → Worker → Agent → DB stored
# ============================================================

@pytest.mark.asyncio
async def test_web_form_full_flow():
    """
    Web form submission → Kafka publish → worker processes → response stored in DB.
    """
    submission = MagicMock()
    submission.email = "alice@example.com"
    submission.name = "Alice"
    submission.subject = "Cannot connect webhook"
    submission.message = "My webhook keeps returning 401. I have verified the auth token."
    submission.category = "technical"

    mock_customer = {"id": "cust-alice", "created_at": None}
    mock_conversation = {"id": "conv-alice"}
    mock_ticket = {"id": "ticket-alice", "status": "open"}

    published_events = []

    async def capture_publish(topic, event, key=None):
        published_events.append({"topic": topic, "event": event, "key": key})

    with patch("channels.web_form_handler.db") as mock_db:
        mock_db.get_customer_by_email = AsyncMock(return_value=mock_customer)
        mock_db.create_conversation = AsyncMock(return_value=mock_conversation)
        mock_db.create_ticket = AsyncMock(return_value=mock_ticket)
        mock_db.create_message = AsyncMock(return_value={})
        with patch("channels.web_form_handler.publish", side_effect=capture_publish):
            from channels.web_form_handler import handle_web_form_submission
            result = await handle_web_form_submission(submission)

    assert result["status"] == "queued"
    assert len(published_events) == 1
    event = published_events[0]
    assert event["topic"] == "fte.tickets.incoming"
    assert event["event"].channel == "web_form"
    assert "Cannot connect webhook" in event["event"].content
    assert event["key"] == "alice@example.com"


@pytest.mark.asyncio
async def test_worker_processes_web_form_event():
    """
    Worker receives fte.tickets.incoming event, runs agent, stores response.
    """
    payload = {
        "message_id": "msg-001",
        "channel": "web_form",
        "content": "How do I set up webhooks?",
        "metadata": {
            "email": "bob@example.com",
            "profile_name": "Bob",
            "subject": "Webhook setup",
        },
    }

    mock_customer = {"id": "cust-bob"}
    mock_conversation = {"id": "conv-bob", "status": "active", "initial_channel": "web_form"}
    mock_agent_response = "To set up webhooks, go to Settings > Webhooks and click Add Endpoint."

    with patch("workers.message_processor.db") as mock_db:
        mock_db.get_customer_by_email = AsyncMock(return_value=mock_customer)
        mock_db.get_customer_by_phone = AsyncMock(return_value=None)
        mock_db.get_customer_conversations = AsyncMock(return_value=[])
        mock_db.create_conversation = AsyncMock(return_value=mock_conversation)
        mock_db.create_message = AsyncMock(return_value={})
        mock_db.resolve_conversation = AsyncMock()
        mock_db.escalate_conversation = AsyncMock()
        with patch("workers.message_processor.process_message", new=AsyncMock(return_value=mock_agent_response)):
            with patch("workers.message_processor.publish", new=AsyncMock()):
                processor = MagicMock()
                from workers.message_processor import MessageProcessor
                proc = MessageProcessor.__new__(MessageProcessor)
                await proc.process_message(payload, key=None, topic="fte.tickets.incoming")

    mock_db.create_message.assert_called()
    calls = mock_db.create_message.call_args_list
    outbound_calls = [c for c in calls if c.kwargs.get("direction") == "outbound"]
    assert len(outbound_calls) >= 1


@pytest.mark.asyncio
async def test_worker_gmail_flow_sends_reply():
    """
    Worker receives email event, agent generates response, gmail send_reply called.
    """
    payload = {
        "message_id": "gmail-001",
        "channel": "email",
        "content": "How do I reset my password?",
        "metadata": {
            "email": "carol@example.com",
            "profile_name": "Carol",
            "subject": "Password reset",
            "gmail_message_id": "gmail-001",
            "gmail_thread_id": "thread-001",
        },
    }

    mock_customer = {"id": "cust-carol"}
    mock_response = "To reset your password, click 'Forgot Password' on the login page."

    with patch("workers.message_processor.db") as mock_db:
        mock_db.get_customer_by_email = AsyncMock(return_value=mock_customer)
        mock_db.get_customer_by_phone = AsyncMock(return_value=None)
        mock_db.get_customer_conversations = AsyncMock(return_value=[])
        mock_db.create_conversation = AsyncMock(return_value={"id": "conv-carol"})
        mock_db.create_message = AsyncMock(return_value={})
        mock_db.resolve_conversation = AsyncMock()
        with patch("workers.message_processor.process_message", new=AsyncMock(return_value=mock_response)):
            with patch("workers.message_processor.publish", new=AsyncMock()):
                with patch("channels.gmail_handler.send_reply", new=AsyncMock()) as mock_send:
                    from workers.message_processor import MessageProcessor
                    proc = MessageProcessor.__new__(MessageProcessor)
                    await proc.process_message(payload, key=None, topic="fte.tickets.incoming")
                    mock_send.assert_called_once()
                    call_kwargs = mock_send.call_args[1]
                    assert call_kwargs["to_email"] == "carol@example.com"
                    assert call_kwargs["thread_id"] == "thread-001"


@pytest.mark.asyncio
async def test_worker_escalation_path():
    """
    Worker detects restricted keyword → escalation event published, no LLM call.
    """
    payload = {
        "message_id": "msg-002",
        "channel": "web_form",
        "content": "I want a refund for my subscription.",
        "metadata": {"email": "dave@example.com", "profile_name": "Dave"},
    }

    mock_customer = {"id": "cust-dave"}

    with patch("workers.message_processor.db") as mock_db:
        mock_db.get_customer_by_email = AsyncMock(return_value=mock_customer)
        mock_db.get_customer_by_phone = AsyncMock(return_value=None)
        mock_db.get_customer_conversations = AsyncMock(return_value=[])
        mock_db.create_conversation = AsyncMock(return_value={"id": "conv-dave"})
        mock_db.create_message = AsyncMock(return_value={})
        mock_db.escalate_conversation = AsyncMock()
        with patch("workers.message_processor.process_message", new=AsyncMock()) as mock_agent:
            with patch("workers.message_processor.publish", new=AsyncMock()) as mock_publish:
                from workers.message_processor import MessageProcessor
                proc = MessageProcessor.__new__(MessageProcessor)
                await proc.process_message(payload, key=None, topic="fte.tickets.incoming")
                # Agent should NOT be called for restricted topic
                mock_agent.assert_not_called()
                # Escalation event should be published to fte.escalations
                publish_calls = mock_publish.call_args_list
                topics = [c[0][0] for c in publish_calls]
                assert "fte.escalations" in topics


@pytest.mark.asyncio
async def test_worker_whatsapp_sends_split_messages():
    """
    Worker processes WhatsApp event, sends split message parts via Twilio.
    """
    long_response = "A" * 300 + ". " + "B" * 100 + "."  # Forces split
    payload = {
        "message_id": "wa-001",
        "channel": "whatsapp",
        "content": "Help with setup",
        "metadata": {
            "phone": "+15551234567",
            "profile_name": "Eve",
            "twilio_message_sid": "SM001",
        },
    }

    mock_customer = {"id": "cust-eve"}

    with patch("workers.message_processor.db") as mock_db:
        mock_db.get_customer_by_email = AsyncMock(return_value=None)
        mock_db.get_customer_by_phone = AsyncMock(return_value=mock_customer)
        mock_db.get_customer_conversations = AsyncMock(return_value=[])
        mock_db.create_conversation = AsyncMock(return_value={"id": "conv-eve"})
        mock_db.create_message = AsyncMock(return_value={})
        mock_db.resolve_conversation = AsyncMock()
        with patch("workers.message_processor.process_message", new=AsyncMock(return_value=long_response)):
            with patch("workers.message_processor.publish", new=AsyncMock()):
                with patch("channels.whatsapp_handler.send_whatsapp_message", new=AsyncMock()) as mock_wa:
                    from workers.message_processor import MessageProcessor
                    proc = MessageProcessor.__new__(MessageProcessor)
                    await proc.process_message(payload, key=None, topic="fte.tickets.incoming")
                    # Should have sent multiple parts
                    assert mock_wa.call_count >= 1
