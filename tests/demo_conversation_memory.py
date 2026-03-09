#!/usr/bin/env python3
"""
Demo: Conversation Memory & Cross-Channel Tracking

Shows how the agent remembers context across multiple messages
and even when customers switch channels.
"""

import sys
sys.path.insert(0, 'src')

from agent.loop import process
from agent.conversation import get_manager


def print_conversation_state(customer_id: str):
    """Print current conversation state."""
    manager = get_manager()
    ctx = manager.get_context(customer_id)

    if not ctx:
        print("  No conversation found")
        return

    print(f"\n  📊 Conversation State for {customer_id}")
    print(f"  ─────────────────────────────────────────────────────────")
    print(f"  Conversation ID: {ctx.conversation_id}")
    print(f"  Original channel: {ctx.original_channel}")
    print(f"  Current channel: {ctx.current_channel}")
    print(f"  Messages: {len(ctx.messages)}")
    print(f"  Sentiment: {ctx.sentiment_score:.2f} (-1=negative, 1=positive)")
    print(f"  Topics: {', '.join(ctx.topics) if ctx.topics else 'none'}")
    print(f"  Resolution: {ctx.resolution_status}")

    if ctx.channel_switches:
        print(f"  Channel switches: {len(ctx.channel_switches)}")
        for switch in ctx.channel_switches:
            print(f"    • {switch.from_channel} → {switch.to_channel}")

    print(f"\n  💬 Message History:")
    for i, msg in enumerate(ctx.messages[-5:], 1):  # Last 5 messages
        sender = "👤 Customer" if msg.is_customer else "🤖 Agent"
        escalated = " [ESCALATED]" if msg.escalated else ""
        print(f"    {i}. {sender} ({msg.channel}){escalated}")
        print(f"       {msg.content[:80]}...")
    print()


print("╔══════════════════════════════════════════════════════════════════╗")
print("║         CONVERSATION MEMORY DEMO                                 ║")
print("╚══════════════════════════════════════════════════════════════════╝")
print()

# ═══════════════════════════════════════════════════════════════════════
# Scenario 1: Single channel conversation
# ═══════════════════════════════════════════════════════════════════════
print("📧 SCENARIO 1: Email Conversation")
print("─────────────────────────────────────────────────────────────────")
print()

customer_email = "sarah@example.com"

# Message 1: Initial question
print("Message 1: Customer asks about labels")
result1 = process({
    'channel': 'email',
    'customer_email': customer_email,
    'display_name': 'Sarah Johnson',
    'subject': 'Labels question',
    'content': 'How do I add labels to my issues?'
})
print(f"Agent response: {result1.response_text[:100]}...")
print_conversation_state(customer_email)

# Message 2: Follow-up question
print("\nMessage 2: Customer asks follow-up")
result2 = process({
    'channel': 'email',
    'customer_email': customer_email,
    'display_name': 'Sarah Johnson',
    'subject': 'Re: Labels question',
    'content': 'Thanks! Can I create custom labels?'
})
print(f"Agent response: {result2.response_text[:100]}...")
print_conversation_state(customer_email)

# Message 3: Thank you
print("\nMessage 3: Customer says thank you")
result3 = process({
    'channel': 'email',
    'customer_email': customer_email,
    'display_name': 'Sarah Johnson',
    'subject': 'Re: Labels question',
    'content': 'Perfect, thank you so much!'
})
print(f"Agent response: {result3.response_text[:100]}...")
print_conversation_state(customer_email)

print("\n" + "="*70 + "\n")

# ═══════════════════════════════════════════════════════════════════════
# Scenario 2: Cross-channel conversation
# ═══════════════════════════════════════════════════════════════════════
print("📱 SCENARIO 2: Cross-Channel Conversation")
print("─────────────────────────────────────────────────────────────────")
print()

customer_email2 = "mike@startup.io"
customer_phone = "+15551234567"

# Link phone to email (simulating customer providing both)
manager = get_manager()
manager.link_phone_to_email(customer_phone, customer_email2)

# Message 1: Start on WhatsApp
print("Message 1: Customer starts on WhatsApp")
result1 = process({
    'channel': 'whatsapp',
    'customer_phone': customer_phone,
    'customer_name': 'Mike',
    'content': 'how do i assign tasks?'
})
print(f"Agent response: {result1.response_text[:100]}...")
print_conversation_state(customer_email2)

# Message 2: Switch to email for detailed question
print("\nMessage 2: Customer switches to email")
result2 = process({
    'channel': 'email',
    'customer_email': customer_email2,
    'display_name': 'Mike Chen',
    'subject': 'Bulk assignment question',
    'content': 'I need to assign 50 issues to one person. Is there a bulk action?'
})
print(f"Agent response: {result2.response_text[:100]}...")
print_conversation_state(customer_email2)

# Message 3: Back to WhatsApp
print("\nMessage 3: Customer replies on WhatsApp")
result3 = process({
    'channel': 'whatsapp',
    'customer_phone': customer_phone,
    'customer_name': 'Mike',
    'content': 'awesome thanks!'
})
print(f"Agent response: {result3.response_text[:100]}...")
print_conversation_state(customer_email2)

print("\n" + "="*70 + "\n")

# ═══════════════════════════════════════════════════════════════════════
# Scenario 3: Negative sentiment tracking
# ═══════════════════════════════════════════════════════════════════════
print("😠 SCENARIO 3: Negative Sentiment Tracking")
print("─────────────────────────────────────────────────────────────────")
print()

customer_email3 = "frustrated@company.com"

# Message 1: Frustrated customer
print("Message 1: Frustrated customer")
result1 = process({
    'channel': 'email',
    'customer_email': customer_email3,
    'display_name': 'Frustrated User',
    'subject': 'This is terrible',
    'content': 'This app is garbage!!! Nothing works!!'
})
print(f"Escalated: {result1.is_escalated}")
print(f"Reason: {result1.escalation.reason}")
print_conversation_state(customer_email3)

print("\n" + "="*70 + "\n")

# ═══════════════════════════════════════════════════════════════════════
# Summary
# ═══════════════════════════════════════════════════════════════════════
print("╔══════════════════════════════════════════════════════════════════╗")
print("║                    SUMMARY                                       ║")
print("╚══════════════════════════════════════════════════════════════════╝")
print()
print("✅ Conversation memory working")
print("✅ Cross-channel tracking (WhatsApp ↔ Email)")
print("✅ Sentiment analysis (-1 to 1 scale)")
print("✅ Topic extraction from KB results")
print("✅ Resolution status tracking (pending/solved/escalated)")
print("✅ Message history (last 20 messages kept)")
print()
print("Features demonstrated:")
print("  • Email conversation with follow-ups")
print("  • Cross-channel identity resolution (phone → email)")
print("  • Channel switch tracking")
print("  • Sentiment scoring (positive thank-you vs negative frustration)")
print("  • Topic extraction (labels, assigning, bulk actions)")
print("  • Resolution status updates")
print()
