"""
ticket_manager.py — Ticket management system for MCP integration.

Manages support tickets with IDs, priorities, and lifecycle tracking.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from datetime import datetime, timezone
import uuid


@dataclass
class Ticket:
    """A support ticket."""
    ticket_id: str
    customer_id: str
    issue: str
    priority: str  # low | medium | high | urgent | critical
    channel: str   # email | whatsapp | web_form
    status: str    # open | in_progress | resolved | escalated | closed
    created_at: str
    updated_at: str
    assigned_to: Optional[str] = None
    resolution: Optional[str] = None
    escalation_id: Optional[str] = None
    escalation_reason: Optional[str] = None
    messages: List[str] = field(default_factory=list)


class TicketManager:
    """
    Manages support tickets.
    In-memory storage for prototype. Use database for production.
    """

    def __init__(self):
        self._tickets: Dict[str, Ticket] = {}
        self._customer_tickets: Dict[str, List[str]] = {}  # customer_id -> [ticket_ids]

    def create_ticket(
        self,
        customer_id: str,
        issue: str,
        priority: str,
        channel: str,
    ) -> Ticket:
        """Create a new support ticket."""
        now = datetime.now(timezone.utc).isoformat()
        ticket_id = f"TKT-{str(uuid.uuid4())[:8].upper()}"

        ticket = Ticket(
            ticket_id=ticket_id,
            customer_id=customer_id,
            issue=issue,
            priority=priority,
            channel=channel,
            status="open",
            created_at=now,
            updated_at=now,
        )

        self._tickets[ticket_id] = ticket

        # Track customer's tickets
        if customer_id not in self._customer_tickets:
            self._customer_tickets[customer_id] = []
        self._customer_tickets[customer_id].append(ticket_id)

        return ticket

    def get_ticket(self, ticket_id: str) -> Optional[Ticket]:
        """Get a ticket by ID."""
        return self._tickets.get(ticket_id)

    def update_ticket(
        self,
        ticket_id: str,
        status: Optional[str] = None,
        assigned_to: Optional[str] = None,
        resolution: Optional[str] = None,
    ):
        """Update ticket fields."""
        ticket = self._tickets.get(ticket_id)
        if not ticket:
            return

        if status:
            ticket.status = status
        if assigned_to:
            ticket.assigned_to = assigned_to
        if resolution:
            ticket.resolution = resolution

        ticket.updated_at = datetime.now(timezone.utc).isoformat()

    def add_message(self, ticket_id: str, message: str):
        """Add a message to ticket history."""
        ticket = self._tickets.get(ticket_id)
        if ticket:
            ticket.messages.append(message)
            ticket.updated_at = datetime.now(timezone.utc).isoformat()

    def escalate_ticket(self, ticket_id: str, reason: str) -> str:
        """Escalate a ticket to human agent."""
        ticket = self._tickets.get(ticket_id)
        if not ticket:
            raise ValueError(f"Ticket {ticket_id} not found")

        escalation_id = f"ESC-{str(uuid.uuid4())[:8].upper()}"
        ticket.status = "escalated"
        ticket.escalation_id = escalation_id
        ticket.escalation_reason = reason
        ticket.updated_at = datetime.now(timezone.utc).isoformat()

        return escalation_id

    def get_customer_tickets(self, customer_id: str) -> List[Ticket]:
        """Get all tickets for a customer."""
        ticket_ids = self._customer_tickets.get(customer_id, [])
        return [self._tickets[tid] for tid in ticket_ids if tid in self._tickets]

    def list_tickets(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        limit: int = 50,
    ) -> List[Ticket]:
        """List tickets with optional filters."""
        tickets = list(self._tickets.values())

        if status:
            tickets = [t for t in tickets if t.status == status]
        if priority:
            tickets = [t for t in tickets if t.priority == priority]

        # Sort by created_at descending
        tickets.sort(key=lambda t: t.created_at, reverse=True)

        return tickets[:limit]


# Global ticket manager instance
_ticket_manager = TicketManager()


def get_ticket_manager() -> TicketManager:
    """Get the global ticket manager instance."""
    return _ticket_manager
