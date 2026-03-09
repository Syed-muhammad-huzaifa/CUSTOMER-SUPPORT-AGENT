#!/usr/bin/env python3
"""
Demo: MCP Server Tools in Action

Shows how external systems can use the MCP server to interact
with the customer support agent through standardized tools.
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


def print_section(title: str):
    """Print a section header."""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")


def print_json(data: dict, indent: int = 2):
    """Pretty print JSON data."""
    print(json.dumps(data, indent=indent))


async def demo_knowledge_base_search():
    """Demo: Search knowledge base."""
    print_section("📚 DEMO 1: Knowledge Base Search")

    print("Searching for 'labels'...")
    result = await search_knowledge_base("How do I add labels?", max_results=3)
    data = json.loads(result)

    print(f"\nFound {data['count']} results:")
    for i, r in enumerate(data['results'], 1):
        print(f"\n{i}. {r['section_title']}")
        print(f"   Score: {r['relevance_score']:.2f}")
        print(f"   Content: {r['content'][:100]}...")


async def demo_ticket_workflow():
    """Demo: Complete ticket workflow."""
    print_section("🎫 DEMO 2: Complete Ticket Workflow")

    # Step 1: Create ticket
    print("Step 1: Creating ticket...")
    create_result = await create_ticket(
        customer_id="demo@example.com",
        issue="Cannot bulk assign issues to team members",
        priority=Priority.HIGH,
        channel=Channel.EMAIL
    )
    create_data = json.loads(create_result)
    ticket_id = create_data['ticket_id']
    print(f"✅ Created ticket: {ticket_id}")
    print_json(create_data)

    # Step 2: Check status
    print("\n\nStep 2: Checking ticket status...")
    status_result = await get_ticket_status(ticket_id)
    status_data = json.loads(status_result)
    print(f"Status: {status_data['status']}")
    print(f"Priority: {status_data['priority']}")
    print(f"Channel: {status_data['channel']}")

    # Step 3: Send response through agent
    print("\n\nStep 3: Sending response through agent pipeline...")
    response_result = await send_response(
        ticket_id=ticket_id,
        message="How do I bulk assign issues?",
        channel=Channel.EMAIL
    )
    response_data = json.loads(response_result)
    print(f"✅ Response sent ({response_data['response_length']} chars)")
    print(f"Escalated: {response_data['escalated']}")
    print(f"Sentiment: {response_data['sentiment']:.2f}")

    # Step 4: Check updated status
    print("\n\nStep 4: Checking updated status...")
    status_result2 = await get_ticket_status(ticket_id)
    status_data2 = json.loads(status_result2)
    print(f"Status changed: {status_data['status']} → {status_data2['status']}")
    print(f"Messages: {status_data2['message_count']}")

    return ticket_id


async def demo_customer_history():
    """Demo: Customer history across channels."""
    print_section("📊 DEMO 3: Customer History Tracking")

    customer_email = "history@example.com"

    # Create multiple tickets
    print("Creating tickets across different channels...")

    ticket1 = await create_ticket(
        customer_id=customer_email,
        issue="How do I add labels?",
        priority=Priority.LOW,
        channel=Channel.EMAIL
    )

    ticket2 = await create_ticket(
        customer_id=customer_email,
        issue="Need help with custom fields",
        priority=Priority.MEDIUM,
        channel=Channel.WHATSAPP
    )

    ticket3 = await create_ticket(
        customer_id=customer_email,
        issue="Bulk operations not working",
        priority=Priority.HIGH,
        channel=Channel.WEB_FORM
    )

    print("✅ Created 3 tickets across Email, WhatsApp, and Web Form")

    # Get customer history
    print(f"\n\nFetching complete history for {customer_email}...")
    history_result = await get_customer_history(customer_email)
    history_data = json.loads(history_result)

    print(f"\n📧 Customer: {history_data['customer_id']}")
    print(f"Total tickets: {len(history_data['tickets'])}")

    print("\nTickets by channel:")
    for ticket in history_data['tickets']:
        print(f"  • {ticket['ticket_id']} ({ticket['channel']}) - {ticket['priority']} priority")
        print(f"    Issue: {ticket['issue'][:50]}...")


async def demo_escalation():
    """Demo: Ticket escalation."""
    print_section("🚨 DEMO 4: Ticket Escalation")

    # Create ticket
    print("Creating ticket that needs escalation...")
    create_result = await create_ticket(
        customer_id="escalate@example.com",
        issue="Need pricing information for enterprise plan",
        priority=Priority.URGENT,
        channel=Channel.EMAIL
    )
    create_data = json.loads(create_result)
    ticket_id = create_data['ticket_id']
    print(f"✅ Created ticket: {ticket_id}")

    # Escalate
    print("\n\nEscalating to human agent...")
    escalate_result = await escalate_to_human(
        ticket_id=ticket_id,
        reason="pricing_or_billing"
    )
    escalate_data = json.loads(escalate_result)

    print(f"✅ Escalated!")
    print(f"Escalation ID: {escalate_data['escalation_id']}")
    print(f"Reason: {escalate_data['reason']}")
    print(f"Status: {escalate_data['status']}")

    # Check final status
    print("\n\nFinal ticket status:")
    status_result = await get_ticket_status(ticket_id)
    status_data = json.loads(status_result)
    print(f"Escalated: {status_data['escalated']}")
    print(f"Escalation ID: {status_data['escalation_id']}")
    print(f"Escalation Reason: {status_data['escalation_reason']}")


async def demo_list_tickets():
    """Demo: List and filter tickets."""
    print_section("📋 DEMO 5: List and Filter Tickets")

    # Create various tickets
    print("Creating sample tickets...")
    await create_ticket("user1@example.com", "Issue 1", Priority.LOW, Channel.EMAIL)
    await create_ticket("user2@example.com", "Issue 2", Priority.HIGH, Channel.WHATSAPP)
    await create_ticket("user3@example.com", "Issue 3", Priority.URGENT, Channel.WEB_FORM)
    print("✅ Created 3 sample tickets")

    # List all open tickets
    print("\n\nListing all open tickets...")
    all_result = await list_open_tickets()
    all_data = json.loads(all_result)
    print(f"Total open tickets: {all_data['count']}")

    # Filter by priority
    print("\n\nFiltering by priority=HIGH...")
    high_result = await list_open_tickets(priority="high")
    high_data = json.loads(high_result)
    print(f"High priority tickets: {high_data['count']}")
    for ticket in high_data['tickets'][:3]:
        print(f"  • {ticket['ticket_id']} - {ticket['priority']} - {ticket['channel']}")

    # Filter by status
    print("\n\nFiltering by status=escalated...")
    escalated_result = await list_open_tickets(status="escalated")
    escalated_data = json.loads(escalated_result)
    print(f"Escalated tickets: {escalated_data['count']}")
    for ticket in escalated_data['tickets'][:3]:
        print(f"  • {ticket['ticket_id']} - {ticket['issue'][:40]}...")


async def main():
    """Run all demos."""
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║              MCP SERVER TOOLS DEMO                               ║")
    print("╚══════════════════════════════════════════════════════════════════╝")
    print()
    print("This demo shows how external systems can use the MCP server")
    print("to interact with the customer support agent through 7 tools:")
    print()
    print("  1. search_knowledge_base  - Search product docs")
    print("  2. create_ticket          - Create support tickets")
    print("  3. get_customer_history   - Get customer interaction history")
    print("  4. escalate_to_human      - Escalate to human agent")
    print("  5. send_response          - Send response via channel")
    print("  6. get_ticket_status      - Get ticket status")
    print("  7. list_open_tickets      - List/filter tickets")
    print()

    await demo_knowledge_base_search()
    await demo_ticket_workflow()
    await demo_customer_history()
    await demo_escalation()
    await demo_list_tickets()

    print_section("✅ DEMO COMPLETE")
    print("All MCP tools demonstrated successfully!")
    print()
    print("Next steps:")
    print("  • Run the MCP server: python mcp_server.py")
    print("  • Connect external tools via MCP protocol")
    print("  • Integrate with Claude Desktop, IDEs, or custom clients")
    print()


if __name__ == "__main__":
    asyncio.run(main())
