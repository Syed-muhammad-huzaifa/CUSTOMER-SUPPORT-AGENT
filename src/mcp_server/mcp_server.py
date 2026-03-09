"""
mcp_server.py — MCP Server for Customer Success Agent

Exposes the customer support agent's capabilities as MCP tools.
Follows the Model Context Protocol specification.

Tools:
- search_knowledge_base: Search product documentation
- create_ticket: Create a support ticket with channel tracking
- get_customer_history: Get customer's interaction history across all channels
- escalate_to_human: Escalate a ticket to human agent
- send_response: Send response via appropriate channel
- get_ticket_status: Get current status of a ticket
- list_open_tickets: List all open tickets
"""

import sys
import os
import json
from enum import Enum
from typing import Optional

# Add parent directory (src) to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mcp.server import FastMCP

from agent.knowledge import search as kb_search
from agent.conversation import get_manager as get_conversation_manager
from agent.ticket_manager import get_ticket_manager
from agent.loop import process


class Channel(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    WEB_FORM = "web_form"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"
    CRITICAL = "critical"


# Initialize server
server = FastMCP("customer-success-agent")


@server.tool()
async def search_knowledge_base(query: str, max_results: int = 3) -> str:
    """
    Search product documentation for relevant information.

    Args:
        query: Search query string
        max_results: Maximum number of results to return (default: 3)

    Returns:
        JSON string with search results containing section titles and content
    """
    try:
        results = kb_search(query, top_k=max_results)

        if not results:
            return json.dumps({
                "success": True,
                "results": [],
                "message": "No relevant documentation found"
            })

        formatted_results = [
            {
                "section_title": r.section_title,
                "content": r.content[:500],  # Truncate for readability
                "relevance_score": r.score
            }
            for r in results
        ]

        return json.dumps({
            "success": True,
            "results": formatted_results,
            "count": len(results)
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@server.tool()
async def create_ticket(
    customer_id: str,
    issue: str,
    priority: Priority,
    channel: Channel
) -> str:
    """
    Create a support ticket in the system with channel tracking.

    Args:
        customer_id: Customer's email address (primary identifier)
        issue: Description of the customer's issue
        priority: Ticket priority (low, medium, high, urgent, critical)
        channel: Communication channel (email, whatsapp, web_form)

    Returns:
        JSON string with ticket details including ticket_id
    """
    try:
        ticket_manager = get_ticket_manager()

        ticket = ticket_manager.create_ticket(
            customer_id=customer_id,
            issue=issue,
            priority=priority.value,
            channel=channel.value
        )

        return json.dumps({
            "success": True,
            "ticket_id": ticket.ticket_id,
            "customer_id": ticket.customer_id,
            "priority": ticket.priority,
            "channel": ticket.channel,
            "status": ticket.status,
            "created_at": ticket.created_at
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@server.tool()
async def get_customer_history(customer_id: str) -> str:
    """
    Get customer's interaction history across ALL channels.

    Includes:
    - All messages (customer and agent)
    - Sentiment score
    - Topics discussed
    - Resolution status
    - Channel switches
    - All tickets

    Args:
        customer_id: Customer's email address

    Returns:
        JSON string with complete customer history
    """
    try:
        conv_manager = get_conversation_manager()
        ticket_manager = get_ticket_manager()

        # Get conversation context
        conversation = conv_manager.get_context(customer_id)

        # Get all tickets
        tickets = ticket_manager.get_customer_tickets(customer_id)

        if not conversation and not tickets:
            return json.dumps({
                "success": True,
                "customer_id": customer_id,
                "message": "No history found for this customer"
            })

        result = {
            "success": True,
            "customer_id": customer_id,
        }

        # Add conversation data
        if conversation:
            result["conversation"] = {
                "conversation_id": conversation.conversation_id,
                "original_channel": conversation.original_channel,
                "current_channel": conversation.current_channel,
                "sentiment_score": conversation.sentiment_score,
                "topics": conversation.topics,
                "resolution_status": conversation.resolution_status,
                "message_count": len(conversation.messages),
                "channel_switches": [
                    {
                        "from": sw.from_channel,
                        "to": sw.to_channel,
                        "timestamp": sw.timestamp
                    }
                    for sw in conversation.channel_switches
                ],
                "recent_messages": [
                    {
                        "timestamp": msg.timestamp,
                        "channel": msg.channel,
                        "sender": "customer" if msg.is_customer else "agent",
                        "content": msg.content[:200],  # Truncate
                        "escalated": msg.escalated
                    }
                    for msg in conversation.messages[-10:]  # Last 10 messages
                ]
            }

        # Add ticket data
        if tickets:
            result["tickets"] = [
                {
                    "ticket_id": t.ticket_id,
                    "issue": t.issue,
                    "priority": t.priority,
                    "channel": t.channel,
                    "status": t.status,
                    "created_at": t.created_at,
                    "escalated": t.escalation_id is not None,
                    "escalation_reason": t.escalation_reason
                }
                for t in tickets
            ]

        return json.dumps(result, indent=2)

    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@server.tool()
async def escalate_to_human(ticket_id: str, reason: str) -> str:
    """
    Escalate a ticket to human agent.

    Args:
        ticket_id: Ticket ID to escalate
        reason: Reason for escalation (e.g., pricing_or_billing, legal_or_compliance)

    Returns:
        JSON string with escalation details including escalation_id
    """
    try:
        ticket_manager = get_ticket_manager()

        escalation_id = ticket_manager.escalate_ticket(ticket_id, reason)

        ticket = ticket_manager.get_ticket(ticket_id)

        return json.dumps({
            "success": True,
            "ticket_id": ticket_id,
            "escalation_id": escalation_id,
            "reason": reason,
            "status": ticket.status,
            "escalated_at": ticket.updated_at
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@server.tool()
async def send_response(
    ticket_id: str,
    message: str,
    channel: Channel
) -> str:
    """
    Send response via the appropriate channel.

    Processes the message through the agent's response pipeline:
    - Applies channel-specific formatting
    - Updates conversation history
    - Updates ticket status

    Args:
        ticket_id: Ticket ID to respond to
        message: Response message content
        channel: Channel to send through (email, whatsapp, web_form)

    Returns:
        JSON string with delivery status
    """
    try:
        ticket_manager = get_ticket_manager()

        ticket = ticket_manager.get_ticket(ticket_id)
        if not ticket:
            return json.dumps({
                "success": False,
                "error": f"Ticket {ticket_id} not found"
            })

        # Process through agent pipeline
        result = process({
            'channel': channel.value,
            'customer_email': ticket.customer_id if channel != Channel.WHATSAPP else None,
            'customer_phone': ticket.customer_id if channel == Channel.WHATSAPP else None,
            'subject': f"Re: {ticket.issue[:50]}",
            'content': message
        })

        # Update ticket
        ticket_manager.add_message(ticket_id, result.response_text)

        if result.is_escalated:
            ticket_manager.update_ticket(ticket_id, status="escalated")
        else:
            ticket_manager.update_ticket(ticket_id, status="in_progress")

        return json.dumps({
            "success": True,
            "ticket_id": ticket_id,
            "channel": channel.value,
            "response_length": len(result.response_text),
            "escalated": result.is_escalated,
            "sentiment": result.conversation.sentiment_score if result.conversation else None,
            "delivery_status": "sent"
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@server.tool()
async def get_ticket_status(ticket_id: str) -> str:
    """
    Get current status and details of a ticket.

    Args:
        ticket_id: Ticket ID to query

    Returns:
        JSON string with ticket details
    """
    try:
        ticket_manager = get_ticket_manager()

        ticket = ticket_manager.get_ticket(ticket_id)
        if not ticket:
            return json.dumps({
                "success": False,
                "error": f"Ticket {ticket_id} not found"
            })

        return json.dumps({
            "success": True,
            "ticket_id": ticket.ticket_id,
            "customer_id": ticket.customer_id,
            "issue": ticket.issue,
            "priority": ticket.priority,
            "channel": ticket.channel,
            "status": ticket.status,
            "created_at": ticket.created_at,
            "updated_at": ticket.updated_at,
            "assigned_to": ticket.assigned_to,
            "resolution": ticket.resolution,
            "escalated": ticket.escalation_id is not None,
            "escalation_id": ticket.escalation_id,
            "escalation_reason": ticket.escalation_reason,
            "message_count": len(ticket.messages)
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@server.tool()
async def list_open_tickets(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    limit: int = 50
) -> str:
    """
    List open tickets with optional filters.

    Args:
        status: Filter by status (open, in_progress, escalated, etc.)
        priority: Filter by priority (low, medium, high, urgent, critical)
        limit: Maximum number of tickets to return (default: 50)

    Returns:
        JSON string with list of tickets
    """
    try:
        ticket_manager = get_ticket_manager()

        tickets = ticket_manager.list_tickets(
            status=status,
            priority=priority,
            limit=limit
        )

        return json.dumps({
            "success": True,
            "count": len(tickets),
            "tickets": [
                {
                    "ticket_id": t.ticket_id,
                    "customer_id": t.customer_id,
                    "issue": t.issue[:100],  # Truncate
                    "priority": t.priority,
                    "channel": t.channel,
                    "status": t.status,
                    "created_at": t.created_at,
                    "escalated": t.escalation_id is not None
                }
                for t in tickets
            ]
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


if __name__ == "__main__":
    print("Starting Customer Success Agent MCP Server...")
    print("Available tools:")
    print("  • search_knowledge_base")
    print("  • create_ticket")
    print("  • get_customer_history")
    print("  • escalate_to_human")
    print("  • send_response")
    print("  • get_ticket_status")
    print("  • list_open_tickets")
    print()
    server.run()
