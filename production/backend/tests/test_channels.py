"""
Tests for channel handlers (Gmail, WhatsApp, Web Form).
Verifies normalize → publish flow for all 3 channels.
"""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ============================================================
# Gmail Handler Tests
# ============================================================

class TestGmailHandler:

    def test_validate_pubsub_message_valid(self):
        from channels.gmail_handler import validate_pubsub_message
        body = {"message": {"data": "dGVzdA=="}}
        assert validate_pubsub_message(body) is True

    def test_validate_pubsub_message_missing_data(self):
        from channels.gmail_handler import validate_pubsub_message
        assert validate_pubsub_message({"message": {}}) is False
        assert validate_pubsub_message({}) is False

    def test_decode_pubsub_data(self):
        import base64
        import json
        from channels.gmail_handler import decode_pubsub_data
        payload = {"historyId": "12345", "emailAddress": "test@example.com"}
        encoded = base64.b64encode(json.dumps(payload).encode()).decode()
        result = decode_pubsub_data(encoded)
        assert result["historyId"] == "12345"

    @pytest.mark.asyncio
    async def test_handle_gmail_webhook_invalid_message(self):
        from channels.gmail_handler import handle_gmail_webhook
        result = await handle_gmail_webhook({"no_message": True})
        assert result["status"] == "invalid"

    @pytest.mark.asyncio
    async def test_handle_gmail_webhook_publishes_to_kafka(self):
        import base64, json
        from channels.gmail_handler import handle_gmail_webhook

        history_id = "99999"
        payload = {"historyId": history_id, "emailAddress": "support@test.com"}
        encoded = base64.b64encode(json.dumps(payload).encode()).decode()
        body = {"message": {"data": encoded}}

        mock_email = {
            "message_id": "msg-001",
            "customer_email": "customer@example.com",
            "sender_name": "Test User",
            "subject": "Login broken",
            "body": "I cannot log in to the app.",
            "thread_id": "thread-001",
        }

        with patch("channels.gmail_handler._fetch_new_messages", new=AsyncMock(return_value=[mock_email])):
            with patch("channels.gmail_handler.publish", new=AsyncMock()) as mock_publish:
                with patch.dict("os.environ", {"GMAIL_USER_EMAIL": "support@test.com"}):
                    result = await handle_gmail_webhook(body)
                    assert result["status"] == "ok"
                    assert result["published"] == 1
                    mock_publish.assert_called_once()
                    event_arg = mock_publish.call_args[0][1]
                    assert event_arg.channel == "email"
                    assert event_arg.content == "I cannot log in to the app."

    @pytest.mark.asyncio
    async def test_gmail_skips_own_sent_emails(self):
        import base64, json
        from channels.gmail_handler import handle_gmail_webhook

        history_id = "99998"
        payload = {"historyId": history_id}
        encoded = base64.b64encode(json.dumps(payload).encode()).decode()
        body = {"message": {"data": encoded}}

        mock_email = {
            "message_id": "msg-002",
            "customer_email": "support@test.com",  # Same as GMAIL_USER_EMAIL
            "sender_name": "Self",
            "subject": "Test",
            "body": "Own sent email",
            "thread_id": "thread-002",
        }

        with patch("channels.gmail_handler._fetch_new_messages", new=AsyncMock(return_value=[mock_email])):
            with patch("channels.gmail_handler.publish", new=AsyncMock()) as mock_publish:
                with patch.dict("os.environ", {"GMAIL_USER_EMAIL": "support@test.com"}):
                    result = await handle_gmail_webhook(body)
                    assert result["published"] == 0
                    mock_publish.assert_not_called()


# ============================================================
# WhatsApp Handler Tests
# ============================================================

class TestWhatsAppHandler:

    def test_parse_twilio_form(self):
        from channels.whatsapp_handler import parse_twilio_form
        form = {
            "From": "whatsapp:+15551234567",
            "Body": "Hello support",
            "MessageSid": "SM123",
            "ProfileName": "John Doe",
        }
        result = parse_twilio_form(form)
        assert result["from_phone"] == "+15551234567"
        assert result["body"] == "Hello support"
        assert result["message_sid"] == "SM123"

    def test_normalize_phone_adds_plus(self):
        from channels.whatsapp_handler import _normalize_phone
        assert _normalize_phone("15551234567") == "+15551234567"
        assert _normalize_phone("+15551234567") == "+15551234567"

    @pytest.mark.asyncio
    async def test_handle_whatsapp_ignores_empty_body(self):
        from channels.whatsapp_handler import handle_whatsapp_webhook
        form = {"From": "whatsapp:+1555", "Body": "", "MessageSid": "SM1", "ProfileName": ""}
        result = await handle_whatsapp_webhook(form)
        assert result["status"] == "ignored"

    @pytest.mark.asyncio
    async def test_handle_whatsapp_queues_message(self):
        from channels.whatsapp_handler import handle_whatsapp_webhook
        import asyncio
        form = {
            "From": "whatsapp:+15551234567",
            "Body": "I need help",
            "MessageSid": "SM999",
            "ProfileName": "Test User",
        }
        with patch("channels.whatsapp_handler._publish_after_burst", new=AsyncMock()):
            result = await handle_whatsapp_webhook(form)
            assert result["status"] == "queued"

    @pytest.mark.asyncio
    async def test_publish_after_burst_sends_to_kafka(self):
        """Merged burst message is published to fte.tickets.incoming."""
        import time
        from channels import whatsapp_handler

        phone = "+15559998888"
        whatsapp_handler._message_buffer[phone] = [
            {"text": "Part 1", "timestamp": time.time(), "message_sid": "SM1", "profile_name": "User"},
            {"text": "Part 2", "timestamp": time.time(), "message_sid": "SM2", "profile_name": "User"},
        ]

        with patch("channels.whatsapp_handler.asyncio.sleep", new=AsyncMock()):
            with patch("channels.whatsapp_handler.publish", new=AsyncMock()) as mock_publish:
                await whatsapp_handler._publish_after_burst(phone)
                mock_publish.assert_called_once()
                event_arg = mock_publish.call_args[0][1]
                assert event_arg.channel == "whatsapp"
                assert "Part 1" in event_arg.content
                assert "Part 2" in event_arg.content


# ============================================================
# Web Form Handler Tests
# ============================================================

class TestWebFormHandler:

    @pytest.mark.asyncio
    async def test_handle_web_form_creates_ticket_and_publishes(self):
        from channels.web_form_handler import handle_web_form_submission

        submission = MagicMock()
        submission.email = "user@example.com"
        submission.name = "Test User"
        submission.subject = "API not working"
        submission.message = "The API returns 500 errors."
        submission.category = "technical"

        mock_customer = {"id": "cust-uuid", "created_at": None}
        mock_conversation = {"id": "conv-uuid"}
        mock_ticket = {"id": "ticket-uuid", "status": "open"}

        with patch("channels.web_form_handler.db") as mock_db:
            mock_db.get_customer_by_email = AsyncMock(return_value=mock_customer)
            mock_db.create_conversation = AsyncMock(return_value=mock_conversation)
            mock_db.create_ticket = AsyncMock(return_value=mock_ticket)
            mock_db.create_message = AsyncMock(return_value={})
            with patch("channels.web_form_handler.publish", new=AsyncMock()) as mock_publish:
                result = await handle_web_form_submission(submission)
                assert result["status"] == "queued"
                assert result["ticket_id"] == "ticket-uuid"
                mock_publish.assert_called_once()
                event_arg = mock_publish.call_args[0][1]
                assert event_arg.channel == "web_form"
                assert "API not working" in event_arg.content

    @pytest.mark.asyncio
    async def test_get_ticket_response_not_found(self):
        from channels.web_form_handler import get_ticket_response
        with patch("channels.web_form_handler.db") as mock_db:
            mock_db.get_ticket_with_messages = AsyncMock(return_value=None)
            result = await get_ticket_response("nonexistent-id")
            assert "error" in result

    @pytest.mark.asyncio
    async def test_get_ticket_response_pending(self):
        from channels.web_form_handler import get_ticket_response
        with patch("channels.web_form_handler.db") as mock_db:
            mock_db.get_ticket_with_messages = AsyncMock(return_value={
                "id": "t-1", "status": "open", "messages": []
            })
            result = await get_ticket_response("t-1")
            assert result["pending"] is True
            assert result["response"] is None
