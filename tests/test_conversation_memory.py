"""
test_conversation_memory.py

Tests for conversation memory, cross-channel tracking,
sentiment analysis, and resolution status.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agent.loop import process
from agent.conversation import get_manager, ConversationManager


def test_conversation_created_on_first_message():
    """First message creates a conversation context."""
    manager = ConversationManager()

    ctx = manager.get_or_create(
        customer_id="test1@example.com",
        channel="email",
    )

    assert ctx is not None
    assert ctx.customer_id == "test1@example.com"
    assert ctx.original_channel == "email"
    assert ctx.current_channel == "email"
    assert ctx.resolution_status == "pending"
    assert len(ctx.messages) == 0


def test_messages_added_to_history():
    """Messages are added to conversation history."""
    manager = ConversationManager()

    from agent.conversation import Message
    from datetime import datetime, timezone

    ctx = manager.get_or_create("test2@example.com", "email")

    msg = Message(
        message_id="msg1",
        timestamp=datetime.now(timezone.utc).isoformat(),
        channel="email",
        content="How do I add labels?",
        is_customer=True,
    )

    manager.add_message("test2@example.com", msg)

    ctx = manager.get_context("test2@example.com")
    assert len(ctx.messages) == 1
    assert ctx.messages[0].content == "How do I add labels?"


def test_sentiment_tracking():
    """Sentiment score updates based on interactions."""
    manager = ConversationManager()

    ctx = manager.get_or_create("test3@example.com", "email")
    assert ctx.sentiment_score == 0.0

    # Positive interaction
    manager.update_sentiment("test3@example.com", 0.5)
    ctx = manager.get_context("test3@example.com")
    assert ctx.sentiment_score > 0.0

    # Negative interaction
    manager.update_sentiment("test3@example.com", -0.8)
    ctx = manager.get_context("test3@example.com")
    assert ctx.sentiment_score < 0.5  # Should decrease


def test_topic_extraction():
    """Topics are extracted and added to conversation."""
    manager = ConversationManager()

    ctx = manager.get_or_create("test4@example.com", "email")
    assert len(ctx.topics) == 0

    manager.add_topic("test4@example.com", "labels")
    manager.add_topic("test4@example.com", "custom_fields")

    ctx = manager.get_context("test4@example.com")
    assert len(ctx.topics) == 2
    assert "labels" in ctx.topics
    assert "custom_fields" in ctx.topics

    # Duplicate topics not added
    manager.add_topic("test4@example.com", "labels")
    ctx = manager.get_context("test4@example.com")
    assert len(ctx.topics) == 2


def test_resolution_status_updates():
    """Resolution status can be updated."""
    manager = ConversationManager()

    ctx = manager.get_or_create("test5@example.com", "email")
    assert ctx.resolution_status == "pending"

    manager.set_resolution_status("test5@example.com", "solved")
    ctx = manager.get_context("test5@example.com")
    assert ctx.resolution_status == "solved"

    manager.set_resolution_status("test5@example.com", "escalated")
    ctx = manager.get_context("test5@example.com")
    assert ctx.resolution_status == "escalated"


def test_channel_switch_tracking():
    """Channel switches are tracked."""
    manager = ConversationManager()

    # Start on email
    ctx = manager.get_or_create("test6@example.com", "email")
    assert ctx.original_channel == "email"
    assert ctx.current_channel == "email"
    assert len(ctx.channel_switches) == 0

    # Switch to whatsapp
    ctx = manager.get_or_create("test6@example.com", "whatsapp")
    assert ctx.original_channel == "email"
    assert ctx.current_channel == "whatsapp"
    assert len(ctx.channel_switches) == 1
    assert ctx.channel_switches[0].from_channel == "email"
    assert ctx.channel_switches[0].to_channel == "whatsapp"

    # Switch back to email
    ctx = manager.get_or_create("test6@example.com", "email")
    assert len(ctx.channel_switches) == 2


def test_cross_channel_phone_to_email_linking():
    """Phone numbers can be linked to email addresses."""
    manager = ConversationManager()

    phone = "+15551234567"
    email = "test7@example.com"

    # Create conversation with phone
    ctx1 = manager.get_or_create(phone, "whatsapp", phone=phone)
    manager.add_topic(phone, "initial_topic")

    # Link phone to email
    manager.link_phone_to_email(phone, email)

    # Conversation should now be under email
    ctx2 = manager.get_context(email)
    assert ctx2 is not None
    assert "initial_topic" in ctx2.topics

    # Phone should map to email
    ctx3 = manager.get_or_create(phone, "whatsapp", phone=phone)
    assert ctx3.customer_id == email


def test_message_history_limit():
    """Message history is limited to last 20 messages."""
    manager = ConversationManager()
    from agent.conversation import Message
    from datetime import datetime, timezone

    ctx = manager.get_or_create("test8@example.com", "email")

    # Add 25 messages
    for i in range(25):
        msg = Message(
            message_id=f"msg{i}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            channel="email",
            content=f"Message {i}",
            is_customer=True,
        )
        manager.add_message("test8@example.com", msg)

    ctx = manager.get_context("test8@example.com")
    assert len(ctx.messages) == 20  # Only last 20 kept
    assert ctx.messages[0].content == "Message 5"  # First 5 dropped


def test_end_to_end_conversation_with_process():
    """Full conversation flow through process() function."""
    # Clear global manager
    from agent.conversation import _manager
    _manager._conversations.clear()
    _manager._phone_to_email.clear()

    email = "e2e@example.com"

    # Message 1: Initial question
    result1 = process({
        'channel': 'email',
        'customer_email': email,
        'display_name': 'E2E User',
        'subject': 'Question',
        'content': 'How do I add labels?'
    })

    assert result1.conversation is not None
    assert result1.conversation.customer_id == email
    assert len(result1.conversation.messages) == 2  # Customer + agent
    assert result1.conversation.resolution_status == "solved"
    assert len(result1.conversation.topics) > 0

    # Message 2: Follow-up
    result2 = process({
        'channel': 'email',
        'customer_email': email,
        'display_name': 'E2E User',
        'subject': 'Re: Question',
        'content': 'Thanks!'
    })

    assert result2.conversation.customer_id == email
    assert len(result2.conversation.messages) == 4  # 2 previous + 2 new
    assert result2.conversation.sentiment_score > 0  # Positive (thanks)


def test_escalation_updates_conversation():
    """Escalations update conversation status and sentiment."""
    from agent.conversation import _manager
    _manager._conversations.clear()

    email = "escalate@example.com"

    result = process({
        'channel': 'email',
        'customer_email': email,
        'display_name': 'Escalate User',
        'subject': 'Pricing',
        'content': 'What is the price?'
    })

    assert result.is_escalated
    assert result.conversation.resolution_status == "escalated"
    assert "pricing_or_billing" in result.conversation.topics
    assert result.conversation.sentiment_score < 0  # Negative (escalation)


def test_negative_sentiment_from_abuse():
    """Abusive language results in negative sentiment."""
    from agent.conversation import _manager
    _manager._conversations.clear()

    email = "angry@example.com"

    result = process({
        'channel': 'email',
        'customer_email': email,
        'display_name': 'Angry User',
        'subject': 'Complaint',
        'content': 'This is garbage!!! Terrible app!!'
    })

    assert result.is_escalated
    assert result.conversation.sentiment_score < -0.2  # Very negative


def test_positive_sentiment_from_thank_you():
    """Thank you messages result in positive sentiment."""
    from agent.conversation import _manager
    _manager._conversations.clear()

    email = "happy@example.com"

    # First message
    process({
        'channel': 'email',
        'customer_email': email,
        'display_name': 'Happy User',
        'subject': 'Question',
        'content': 'How do I add labels?'
    })

    # Thank you message
    result = process({
        'channel': 'email',
        'customer_email': email,
        'display_name': 'Happy User',
        'subject': 'Re: Question',
        'content': 'Perfect, thank you so much!'
    })

    assert result.conversation.sentiment_score > 0.25  # Positive (weighted average dampens it)


if __name__ == "__main__":
    import traceback

    tests = [
        test_conversation_created_on_first_message,
        test_messages_added_to_history,
        test_sentiment_tracking,
        test_topic_extraction,
        test_resolution_status_updates,
        test_channel_switch_tracking,
        test_cross_channel_phone_to_email_linking,
        test_message_history_limit,
        test_end_to_end_conversation_with_process,
        test_escalation_updates_conversation,
        test_negative_sentiment_from_abuse,
        test_positive_sentiment_from_thank_you,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            print(f"✅ {test.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"❌ {test.__name__}")
            print(f"   {e}")
            failed += 1
        except Exception as e:
            print(f"💥 {test.__name__}")
            print(f"   {e}")
            traceback.print_exc()
            failed += 1

    print()
    print(f"Results: {passed} passed, {failed} failed")

    if failed == 0:
        print("✅ All conversation memory tests pass!")
    else:
        print(f"❌ {failed} test(s) failed")
