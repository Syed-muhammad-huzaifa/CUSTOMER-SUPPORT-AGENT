#!/usr/bin/env python3
"""
test_mcp_server.py — Tests for MCP server tools

Tests all 7 MCP tools to ensure they work correctly with the agent.
"""

import sys
import os
import json
import asyncio
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from mcp_server.mcp_server import (
    search_knowledge_base,
    create_ticket,
    get_customer_history,
    escalate_to_human,
    send_response,
    get_ticket_status,
    list_open_tickets,
    Channel,
    Priority,
)
from agent.ticket_manager import get_ticket_manager
from agent.conversation import get_manager


async def test_search_knowledge_base():
    """Test knowledge base search tool."""
    result = await search_knowledge_base("How do I add labels?", max_results=3)
    data = json.loads(result)

    assert data["success"] is True
    assert "results" in data
    assert len(data["results"]) > 0
    assert "section_title" in data["results"][0]
    assert "content" in data["results"][0]
    print("✅ search_knowledge_base")


async def test_create_ticket():
    """Test ticket creation tool."""
    result = await create_ticket(
        customer_id="test@example.com",
        issue="Cannot add labels to issues",
        priority=Priority.MEDIUM,
        channel=Channel.EMAIL
    )
    data = json.loads(result)

    assert data["success"] is True
    assert "ticket_id" in data
    assert data["ticket_id"].startswith("TKT-")
    assert data["customer_id"] == "test@example.com"
    assert data["priority"] == "medium"
    assert data["channel"] == "email"
    assert data["status"] == "open"
    print("✅ create_ticket")

    return data["ticket_id"]


async def test_get_customer_history():
    """Test customer history retrieval."""
    # Create some history first
    ticket_id = await test_create_ticket()

    result = await get_customer_history("test@example.com")
    data = json.loads(result)

    assert data["success"] is True
    assert data["customer_id"] == "test@example.com"
    assert "tickets" in data
    assert len(data["tickets"]) > 0
    print("✅ get_customer_history")


async def test_escalate_to_human():
    """Test ticket escalation tool."""
    # Create ticket first
    ticket_id = await test_create_ticket()

    result = await escalate_to_human(
        ticket_id=ticket_id,
        reason="pricing_or_billing"
    )
    data = json.loads(result)

    assert data["success"] is True
    assert data["ticket_id"] == ticket_id
    assert "escalation_id" in data
    assert data["escalation_id"].startswith("ESC-")
    assert data["reason"] == "pricing_or_billing"
    assert data["status"] == "escalated"
    print("✅ escalate_to_human")


async def test_send_response():
    """Test sending response through agent pipeline."""
    # Create ticket first
    ticket_id = await test_create_ticket()

    result = await send_response(
        ticket_id=ticket_id,
        message="How do I add labels?",
        channel=Channel.EMAIL
    )
    data = json.loads(result)

    assert data["success"] is True
    assert data["ticket_id"] == ticket_id
    assert data["channel"] == "email"
    assert "response_length" in data
    assert data["response_length"] > 0
    assert data["delivery_status"] == "sent"
    print("✅ send_response")


async def test_get_ticket_status():
    """Test ticket status retrieval."""
    # Create ticket first
    ticket_id = await test_create_ticket()

    result = await get_ticket_status(ticket_id)
    data = json.loads(result)

    assert data["success"] is True
    assert data["ticket_id"] == ticket_id
    assert data["customer_id"] == "test@example.com"
    assert "status" in data
    assert "priority" in data
    assert "channel" in data
    print("✅ get_ticket_status")


async def test_list_open_tickets():
    """Test listing tickets with filters."""
    # Create some tickets first
    await test_create_ticket()

    # List all tickets
    result = await list_open_tickets()
    data = json.loads(result)

    assert data["success"] is True
    assert "tickets" in data
    assert data["count"] > 0

    # List by status
    result2 = await list_open_tickets(status="open")
    data2 = json.loads(result2)
    assert data2["success"] is True

    # List by priority
    result3 = await list_open_tickets(priority="medium")
    data3 = json.loads(result3)
    assert data3["success"] is True

    print("✅ list_open_tickets")


async def test_ticket_not_found():
    """Test error handling for non-existent ticket."""
    result = await get_ticket_status("TKT-NOTFOUND")
    data = json.loads(result)

    assert data["success"] is False
    assert "error" in data
    print("✅ ticket_not_found error handling")


async def test_empty_knowledge_base_search():
    """Test KB search with no results."""
    result = await search_knowledge_base("xyzabc123nonexistent", max_results=3)
    data = json.loads(result)

    assert data["success"] is True
    assert len(data["results"]) == 0
    assert "message" in data
    print("✅ empty KB search handling")


async def test_end_to_end_ticket_workflow():
    """Test complete ticket workflow from creation to resolution."""
    # 1. Create ticket
    create_result = await create_ticket(
        customer_id="workflow@example.com",
        issue="Need help with bulk assignment",
        priority=Priority.HIGH,
        channel=Channel.EMAIL
    )
    create_data = json.loads(create_result)
    ticket_id = create_data["ticket_id"]

    # 2. Check initial status
    status_result = await get_ticket_status(ticket_id)
    status_data = json.loads(status_result)
    assert status_data["status"] == "open"

    # 3. Send response
    response_result = await send_response(
        ticket_id=ticket_id,
        message="How do I bulk assign issues?",
        channel=Channel.EMAIL
    )
    response_data = json.loads(response_result)
    assert response_data["success"] is True

    # 4. Check updated status
    status_result2 = await get_ticket_status(ticket_id)
    status_data2 = json.loads(status_result2)
    assert status_data2["status"] == "in_progress"

    # 5. Get customer history
    history_result = await get_customer_history("workflow@example.com")
    history_data = json.loads(history_result)
    assert len(history_data["tickets"]) > 0

    print("✅ end_to_end_ticket_workflow")


async def run_all_tests():
    """Run all MCP server tests."""
    # Clear state
    ticket_manager = get_ticket_manager()
    ticket_manager._tickets.clear()
    ticket_manager._customer_tickets.clear()

    conv_manager = get_manager()
    conv_manager._conversations.clear()
    conv_manager._phone_to_email.clear()

    tests = [
        test_search_knowledge_base,
        test_create_ticket,
        test_get_customer_history,
        test_escalate_to_human,
        test_send_response,
        test_get_ticket_status,
        test_list_open_tickets,
        test_ticket_not_found,
        test_empty_knowledge_base_search,
        test_end_to_end_ticket_workflow,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            await test()
            passed += 1
        except AssertionError as e:
            print(f"❌ {test.__name__}")
            print(f"   {e}")
            failed += 1
        except Exception as e:
            print(f"💥 {test.__name__}")
            print(f"   {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print()
    print(f"Results: {passed} passed, {failed} failed")

    if failed == 0:
        print("✅ All MCP server tests pass!")
    else:
        print(f"❌ {failed} test(s) failed")


if __name__ == "__main__":
    asyncio.run(run_all_tests())
