"""
MCP Server package for Customer Success Agent.

Exposes 7 tools via Model Context Protocol:
- search_knowledge_base
- create_ticket
- get_customer_history
- escalate_to_human
- send_response
- get_ticket_status
- list_open_tickets
"""

from .mcp_server import (
    server,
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

__all__ = [
    "server",
    "search_knowledge_base",
    "create_ticket",
    "get_customer_history",
    "escalate_to_human",
    "send_response",
    "get_ticket_status",
    "list_open_tickets",
    "Channel",
    "Priority",
]
