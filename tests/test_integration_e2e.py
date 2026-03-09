#!/usr/bin/env python3
"""
test_integration_e2e.py — Complete End-to-End Integration Test

Tests the full workflow:
1. Customer sends message via channel
2. Agent processes (normalize → KB → escalation → generate → format)
3. Conversation memory tracks everything
4. MCP tools can access and manage tickets
5. Cross-channel continuity works
"""

import sys
import os
import json
import asyncio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agent.loop import process
from agent.conversation import get_manager
from agent.ticket_manager import get_ticket_manager
from mcp_server.mcp_server import (
    create_ticket,
    get_customer_history,
    send_response,
    get_ticket_status,
    escalate_to_human,
    Channel,
    Priority,
)


def test_scenario_1_email_workflow():
    """Scenario 1: Complete email support workflow."""
    print("\n📧 SCENARIO 1: Email Support Workflow")
    print("─" * 70)

    # Clear state
    conv_manager = get_manager()
    conv_manager._conversations.clear()

    customer_email = "integration_test@example.com"

    # Step 1: Customer asks question
    print("  1. Customer asks: 'How do I add labels?'")
    result1 = process({
        'channel': 'email',
        'customer_email': customer_email,
        'display_name': 'Integration Test',
        'subject': 'Labels question',
        'content': 'How do I add labels to my issues?'
    })

    assert result1.is_escalated == False, "Should not escalate"
    assert len(result1.kb_results) > 0, "Should find KB results"
    assert result1.conversation is not None, "Should have conversation"
    assert len(result1.conversation.messages) == 2, "Should have 2 messages (customer + agent)"
    assert len(result1.conversation.topics) > 0, "Should extract topics from KB results"
    print(f"     ✅ Response generated ({len(result1.response_text)} chars)")
    print(f"     ✅ KB results: {len(result1.kb_results)}")
    print(f"     ✅ Topics: {result1.conversation.topics}")

    # Step 2: Customer follows up
    print("  2. Customer follows up: 'Can I create custom labels?'")
    result2 = process({
        'channel': 'email',
        'customer_email': customer_email,
        'display_name': 'Integration Test',
        'subject': 'Re: Labels question',
        'content': 'Can I create custom labels?'
    })

    assert result2.conversation.customer_id == customer_email, "Same conversation"
    assert len(result2.conversation.messages) == 4, "Should have 4 messages total"
    assert result2.conversation.sentiment_score >= 0, "Neutral/positive sentiment"
    print(f"     ✅ Conversation continued (4 messages)")
    print(f"     ✅ Sentiment: {result2.conversation.sentiment_score:.2f}")

    # Step 3: Customer says thank you
    print("  3. Customer says: 'Perfect, thank you!'")
    result3 = process({
        'channel': 'email',
        'customer_email': customer_email,
        'display_name': 'Integration Test',
        'subject': 'Re: Labels question',
        'content': 'Perfect, thank you so much!'
    })

    assert result3.conversation.sentiment_score > 0.2, "Positive sentiment"
    assert result3.conversation.resolution_status == "solved", "Should be solved"
    print(f"     ✅ Positive sentiment: {result3.conversation.sentiment_score:.2f}")
    print(f"     ✅ Resolution: {result3.conversation.resolution_status}")

    print("  ✅ Scenario 1 PASSED")


async def test_scenario_2_mcp_ticket_workflow():
    """Scenario 2: MCP tools manage ticket lifecycle."""
    print("\n🎫 SCENARIO 2: MCP Ticket Management")
    print("─" * 70)

    # Clear state
    ticket_manager = get_ticket_manager()
    ticket_manager._tickets.clear()
    ticket_manager._customer_tickets.clear()

    customer_email = "mcp_test@example.com"

    # Step 1: Create ticket via MCP
    print("  1. Create ticket via MCP tool")
    create_result = await create_ticket(
        customer_id=customer_email,
        issue="Cannot bulk assign issues to team members",
        priority=Priority.HIGH,
        channel=Channel.EMAIL
    )
    create_data = json.loads(create_result)
    assert create_data["success"] == True, "Ticket creation should succeed"
    ticket_id = create_data["ticket_id"]
    print(f"     ✅ Ticket created: {ticket_id}")

    # Step 2: Send response via MCP (processes through agent)
    print("  2. Send response via MCP tool (agent processes)")
    response_result = await send_response(
        ticket_id=ticket_id,
        message="How do I bulk assign issues?",
        channel=Channel.EMAIL
    )
    response_data = json.loads(response_result)
    assert response_data["success"] == True, "Response should succeed"
    assert response_data["escalated"] == False, "Should not escalate"
    assert response_data["response_length"] > 0, "Should have response"
    print(f"     ✅ Response sent ({response_data['response_length']} chars)")
    print(f"     ✅ Sentiment: {response_data['sentiment']:.2f}")

    # Step 3: Check ticket status
    print("  3. Check ticket status via MCP tool")
    status_result = await get_ticket_status(ticket_id)
    status_data = json.loads(status_result)
    assert status_data["success"] == True, "Status check should succeed"
    assert status_data["status"] == "in_progress", "Should be in progress"
    assert status_data["message_count"] == 1, "Should have 1 message"
    print(f"     ✅ Status: {status_data['status']}")
    print(f"     ✅ Messages: {status_data['message_count']}")

    # Step 4: Get customer history
    print("  4. Get customer history via MCP tool")
    history_result = await get_customer_history(customer_email)
    history_data = json.loads(history_result)
    assert history_data["success"] == True, "History should succeed"
    assert len(history_data["tickets"]) == 1, "Should have 1 ticket"
    assert "conversation" in history_data, "Should have conversation data"
    print(f"     ✅ Tickets: {len(history_data['tickets'])}")
    print(f"     ✅ Conversation tracked: Yes")

    print("  ✅ Scenario 2 PASSED")


async def test_scenario_3_cross_channel_continuity():
    """Scenario 3: Cross-channel conversation continuity."""
    print("\n📱 SCENARIO 3: Cross-Channel Continuity")
    print("─" * 70)

    # Clear state
    conv_manager = get_manager()
    conv_manager._conversations.clear()

    customer_email = "crosschannel@example.com"
    customer_phone = "+15559876543"

    # Link phone to email
    conv_manager.link_phone_to_email(customer_phone, customer_email)

    # Step 1: Start on WhatsApp
    print("  1. Customer starts on WhatsApp")
    result1 = process({
        'channel': 'whatsapp',
        'customer_phone': customer_phone,
        'customer_name': 'Cross Channel',
        'content': 'how do i assign tasks?'
    })

    assert result1.conversation.customer_id == customer_email, "Should map to email"
    assert result1.conversation.original_channel == "whatsapp", "Original channel tracked"
    assert len(result1.response_text) < 200, "WhatsApp should be brief"
    print(f"     ✅ Conversation started (mapped to {customer_email})")
    print(f"     ✅ Response length: {len(result1.response_text)} chars (brief)")

    # Step 2: Switch to email
    print("  2. Customer switches to email")
    result2 = process({
        'channel': 'email',
        'customer_email': customer_email,
        'display_name': 'Cross Channel',
        'subject': 'Follow-up on assignment',
        'content': 'I need more details on bulk assignment'
    })

    assert result2.conversation.customer_id == customer_email, "Same conversation"
    assert result2.conversation.current_channel == "email", "Channel updated"
    assert len(result2.conversation.channel_switches) == 1, "Channel switch tracked"
    assert result2.conversation.channel_switches[0].from_channel == "whatsapp"
    assert result2.conversation.channel_switches[0].to_channel == "email"
    print(f"     ✅ Channel switch tracked: WhatsApp → Email")
    print(f"     ✅ Message count: {len(result2.conversation.messages)}")

    # Step 3: Back to WhatsApp
    print("  3. Customer replies on WhatsApp")
    result3 = process({
        'channel': 'whatsapp',
        'customer_phone': customer_phone,
        'customer_name': 'Cross Channel',
        'content': 'thanks!'
    })

    assert result3.conversation.customer_id == customer_email, "Same conversation"
    assert len(result3.conversation.channel_switches) == 2, "Second switch tracked"
    assert result3.conversation.sentiment_score >= 0, "Should have neutral or positive sentiment"
    print(f"     ✅ Channel switches: {len(result3.conversation.channel_switches)}")
    print(f"     ✅ Sentiment: {result3.conversation.sentiment_score:.2f}")

    print("  ✅ Scenario 3 PASSED")


async def test_scenario_4_escalation_workflow():
    """Scenario 4: Escalation workflow via agent and MCP."""
    print("\n🚨 SCENARIO 4: Escalation Workflow")
    print("─" * 70)

    # Clear state
    conv_manager = get_manager()
    conv_manager._conversations.clear()
    ticket_manager = get_ticket_manager()
    ticket_manager._tickets.clear()

    customer_email = "escalation@example.com"

    # Step 1: Customer asks pricing question (auto-escalates)
    print("  1. Customer asks pricing question")
    result1 = process({
        'channel': 'email',
        'customer_email': customer_email,
        'display_name': 'Escalation Test',
        'subject': 'Pricing inquiry',
        'content': 'What is the price for the enterprise plan?'
    })

    assert result1.is_escalated == True, "Should auto-escalate"
    assert result1.escalation.reason == "pricing_or_billing", "Correct reason"
    assert result1.conversation.resolution_status == "escalated", "Status updated"
    assert "pricing_or_billing" in result1.conversation.topics, "Topic tracked"
    print(f"     ✅ Auto-escalated: {result1.escalation.reason}")
    print(f"     ✅ Resolution status: {result1.conversation.resolution_status}")

    # Step 2: Create ticket via MCP and escalate
    print("  2. Create ticket and escalate via MCP")
    create_result = await create_ticket(
        customer_id=customer_email,
        issue="Need custom contract terms",
        priority=Priority.URGENT,
        channel=Channel.EMAIL
    )
    create_data = json.loads(create_result)
    ticket_id = create_data["ticket_id"]

    escalate_result = await escalate_to_human(ticket_id, "legal_or_compliance")
    escalate_data = json.loads(escalate_result)

    assert escalate_data["success"] == True, "Escalation should succeed"
    assert escalate_data["status"] == "escalated", "Status should be escalated"
    assert "escalation_id" in escalate_data, "Should have escalation ID"
    print(f"     ✅ Ticket escalated: {escalate_data['escalation_id']}")
    print(f"     ✅ Reason: {escalate_data['reason']}")

    print("  ✅ Scenario 4 PASSED")


async def run_all_integration_tests():
    """Run all integration tests."""
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║         INTEGRATION & END-TO-END TESTS                           ║")
    print("╚══════════════════════════════════════════════════════════════════╝")

    passed = 0
    failed = 0

    # Scenario 1: Email workflow
    try:
        test_scenario_1_email_workflow()
        passed += 1
    except AssertionError as e:
        print(f"  ❌ FAILED: {e}")
        failed += 1
    except Exception as e:
        print(f"  💥 ERROR: {e}")
        failed += 1

    # Scenario 2: MCP ticket workflow
    try:
        await test_scenario_2_mcp_ticket_workflow()
        passed += 1
    except AssertionError as e:
        print(f"  ❌ FAILED: {e}")
        failed += 1
    except Exception as e:
        print(f"  💥 ERROR: {e}")
        failed += 1

    # Scenario 3: Cross-channel continuity
    try:
        await test_scenario_3_cross_channel_continuity()
        passed += 1
    except AssertionError as e:
        print(f"  ❌ FAILED: {e}")
        failed += 1
    except Exception as e:
        print(f"  💥 ERROR: {e}")
        failed += 1

    # Scenario 4: Escalation workflow
    try:
        await test_scenario_4_escalation_workflow()
        passed += 1
    except AssertionError as e:
        print(f"  ❌ FAILED: {e}")
        failed += 1
    except Exception as e:
        print(f"  💥 ERROR: {e}")
        failed += 1

    print("\n" + "═" * 70)
    print(f"  Integration Tests: {passed}/{passed + failed} passed")
    if failed == 0:
        print("  ✅ All integration tests PASSED!")
    else:
        print(f"  ❌ {failed} test(s) FAILED")
    print("═" * 70)

    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_integration_tests())
    sys.exit(0 if success else 1)
