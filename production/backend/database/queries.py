



"""
Database access layer - all async queries for Customer Success FTE.
Uses asyncpg connection pool from connection.py.
"""

from __future__ import annotations

import json
import uuid
from typing import Optional
import structlog

from .connection import get_pool

logger = structlog.get_logger(__name__)


# ============================================================
# Customer Operations
# ============================================================

async def create_customer(
    email: Optional[str] = None,
    phone: Optional[str] = None,
    name: Optional[str] = None,
    metadata: Optional[dict] = None,
) -> dict:
    """Create a new customer record. Returns the created customer."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO customers (email, phone, name, metadata)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (email) DO UPDATE SET
                phone = COALESCE(EXCLUDED.phone, customers.phone),
                name = COALESCE(EXCLUDED.name, customers.name)
            RETURNING id, email, phone, name, created_at, metadata
            """,
            email, phone, name, json.dumps(metadata or {}),
        )
        return dict(row)


async def get_customer_by_email(email: str) -> Optional[dict]:
    """Look up a customer by email address."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, email, phone, name, created_at, metadata FROM customers WHERE email = $1",
            email,
        )
        return dict(row) if row else None


async def get_customer_by_phone(phone: str) -> Optional[dict]:
    """Look up a customer by phone number."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id, email, phone, name, created_at, metadata FROM customers WHERE phone = $1",
            phone,
        )
        return dict(row) if row else None


async def get_customer_by_identifier(
    identifier_type: str, identifier_value: str
) -> Optional[dict]:
    """Look up a customer via customer_identifiers table."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT c.id, c.email, c.phone, c.name, c.created_at, c.metadata
            FROM customers c
            JOIN customer_identifiers ci ON c.id = ci.customer_id
            WHERE ci.identifier_type = $1 AND ci.identifier_value = $2
            """,
            identifier_type, identifier_value,
        )
        return dict(row) if row else None


async def add_customer_identifier(
    customer_id: str,
    identifier_type: str,
    identifier_value: str,
    verified: bool = False,
) -> dict:
    """Link an identifier (email/phone/whatsapp) to a customer."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO customer_identifiers (customer_id, identifier_type, identifier_value, verified)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (identifier_type, identifier_value) DO NOTHING
            RETURNING id, customer_id, identifier_type, identifier_value, verified
            """,
            uuid.UUID(customer_id), identifier_type, identifier_value, verified,
        )
        return dict(row) if row else {}


# ============================================================
# Conversation Operations
# ============================================================

async def create_conversation(
    customer_id: str,
    initial_channel: str,
    metadata: Optional[dict] = None,
    external_thread_id: Optional[str] = None,
) -> dict:
    """Create a new conversation record."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO conversations (customer_id, initial_channel, metadata, external_thread_id)
            VALUES ($1, $2, $3, $4)
            RETURNING id, customer_id, initial_channel, started_at, status, external_thread_id
            """,
            uuid.UUID(customer_id), initial_channel, json.dumps(metadata or {}), external_thread_id,
        )
        return dict(row)


async def get_conversation_by_thread_id(external_thread_id: str) -> Optional[dict]:
    """Find an existing conversation by Gmail/WhatsApp thread ID."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT id, customer_id, initial_channel, started_at, status,
                   external_thread_id, current_ticket_id
            FROM conversations
            WHERE external_thread_id = $1
            ORDER BY started_at DESC
            LIMIT 1
            """,
            external_thread_id,
        )
        return dict(row) if row else None


async def get_active_conversation_for_customer(
    customer_id: str, channel: str, within_hours: int = 24
) -> Optional[dict]:
    """
    Find the most recent active/open conversation for a customer on a channel.
    For WhatsApp continuity: reuse conversations started within `within_hours` hours
    so the agent sees prior messages and can do proper back-and-forth.
    """
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT id, customer_id, initial_channel, started_at, status,
                   external_thread_id, current_ticket_id
            FROM conversations
            WHERE customer_id = $1
              AND initial_channel = $2
              AND status IN ('active', 'open')
              AND started_at > NOW() - ($3 * INTERVAL '1 hour')
            ORDER BY started_at DESC
            LIMIT 1
            """,
            uuid.UUID(customer_id), channel, within_hours,
        )
        return dict(row) if row else None


async def set_conversation_ticket(conversation_id: str, ticket_id: str) -> None:
    """Set the current_ticket_id on a conversation."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE conversations SET current_ticket_id = $1 WHERE id = $2",
            uuid.UUID(ticket_id), uuid.UUID(conversation_id),
        )


async def get_customer_conversations(
    customer_id: str,
    limit: int = 10,
) -> list[dict]:
    """Retrieve recent conversations for a customer (across all channels)."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT id, initial_channel, started_at, status, sentiment_score,
                   resolution_type, external_thread_id, current_ticket_id
            FROM conversations
            WHERE customer_id = $1
            ORDER BY started_at DESC
            LIMIT $2
            """,
            uuid.UUID(customer_id), limit,
        )
        return [dict(r) for r in rows]


async def update_conversation_sentiment(
    conversation_id: str, sentiment_score: float
) -> None:
    """Update sentiment score for a conversation."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE conversations SET sentiment_score = $1 WHERE id = $2",
            sentiment_score, uuid.UUID(conversation_id),
        )


async def escalate_conversation(
    conversation_id: str, escalated_to: str
) -> None:
    """Mark a conversation as escalated."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE conversations
            SET status = 'escalated', escalated_to = $1
            WHERE id = $2
            """,
            escalated_to, uuid.UUID(conversation_id),
        )


async def resolve_conversation(
    conversation_id: str, resolution_type: str = "auto_resolved"
) -> None:
    """Mark a conversation as resolved."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE conversations
            SET status = 'resolved', resolution_type = $1, ended_at = NOW()
            WHERE id = $2
            """,
            resolution_type, uuid.UUID(conversation_id),
        )


# ============================================================
# Message Operations
# ============================================================

async def create_message(
    conversation_id: str,
    channel: str,
    direction: str,
    role: str,
    content: str,
    tokens_used: Optional[int] = None,
    latency_ms: Optional[int] = None,
    tool_calls: Optional[list] = None,
    channel_message_id: Optional[str] = None,
) -> dict:
    """Create a new message record."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO messages
                (conversation_id, channel, direction, role, content,
                 tokens_used, latency_ms, tool_calls, channel_message_id)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING id, conversation_id, channel, direction, role, content, created_at, delivery_status
            """,
            uuid.UUID(conversation_id), channel, direction, role, content,
            tokens_used, latency_ms, json.dumps(tool_calls or []), channel_message_id,
        )
        return dict(row)


async def update_message_delivery(
    message_id: str, delivery_status: str
) -> None:
    """Update delivery status of a message."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE messages SET delivery_status = $1 WHERE id = $2",
            delivery_status, uuid.UUID(message_id),
        )


# ============================================================
# Ticket Operations
# ============================================================

async def create_ticket(
    conversation_id: str,
    customer_id: str,
    source_channel: str,
    category: Optional[str] = None,
    priority: str = "medium",
) -> dict:
    """Create a new support ticket."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO tickets (conversation_id, customer_id, source_channel, category, priority)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id, conversation_id, customer_id, source_channel, status, created_at
            """,
            uuid.UUID(conversation_id), uuid.UUID(customer_id),
            source_channel, category, priority,
        )
        return dict(row)


async def get_open_ticket_for_conversation(conversation_id: str) -> Optional[dict]:
    """Return the open/escalated ticket for a conversation if one exists."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT id, conversation_id, customer_id, source_channel, status, created_at
            FROM tickets
            WHERE conversation_id = $1 AND status IN ('open', 'escalated')
            ORDER BY created_at DESC LIMIT 1
            """,
            uuid.UUID(conversation_id),
        )
        return dict(row) if row else None


async def update_ticket_status(ticket_id: str, status: str, resolution_notes: Optional[str] = None) -> Optional[dict]:
    """Update ticket status. Valid statuses: open, resolved, escalated, closed."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            UPDATE tickets
            SET status = $2::varchar,
                resolved_at = CASE WHEN $2::varchar IN ('resolved', 'closed') THEN NOW() ELSE resolved_at END,
                resolution_notes = COALESCE($3, resolution_notes)
            WHERE id = $1
            RETURNING id, status, resolved_at, resolution_notes
            """,
            uuid.UUID(ticket_id), status, resolution_notes,
        )
        return dict(row) if row else None


async def reopen_conversation(conversation_id: str) -> None:
    """Set conversation back to active (e.g. when customer replies to a resolved thread)."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            "UPDATE conversations SET status = 'active' WHERE id = $1",
            uuid.UUID(conversation_id),
        )


async def get_ticket(ticket_id: str) -> Optional[dict]:
    """Get a ticket by ID."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT t.*, c.email as customer_email, c.name as customer_name
            FROM tickets t
            LEFT JOIN customers c ON t.customer_id = c.id
            WHERE t.id = $1
            """,
            uuid.UUID(ticket_id),
        )
        return dict(row) if row else None


async def list_tickets(
    status: Optional[str] = None,
    channel: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    """List tickets with customer info, optionally filtered by status/channel."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        where_parts = []
        params: list = []
        idx = 1
        if status:
            where_parts.append(f"t.status = ${idx}")
            params.append(status); idx += 1
        if channel:
            where_parts.append(f"t.source_channel = ${idx}")
            params.append(channel); idx += 1
        where_clause = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""
        params += [limit, offset]
        rows = await conn.fetch(
            f"""
            SELECT
                t.id, t.source_channel, t.status, t.priority, t.category,
                t.created_at, t.resolved_at, t.resolution_notes,
                c.email as customer_email, c.name as customer_name, c.phone as customer_phone,
                (SELECT content FROM messages WHERE conversation_id = t.conversation_id AND direction = 'inbound' ORDER BY created_at LIMIT 1) as first_message,
                (SELECT content FROM messages WHERE conversation_id = t.conversation_id AND direction = 'outbound' ORDER BY created_at LIMIT 1) as agent_response,
                (SELECT latency_ms FROM messages WHERE conversation_id = t.conversation_id AND direction = 'outbound' ORDER BY created_at LIMIT 1) as response_time_ms
            FROM tickets t
            LEFT JOIN customers c ON t.customer_id = c.id
            {where_clause}
            ORDER BY t.created_at DESC
            LIMIT ${idx} OFFSET ${idx+1}
            """,
            *params,
        )
        return [dict(r) for r in rows]


async def count_tickets(
    status: Optional[str] = None,
    channel: Optional[str] = None,
) -> int:
    """Count tickets with optional filters."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        where_parts = []
        params: list = []
        idx = 1
        if status:
            where_parts.append(f"status = ${idx}")
            params.append(status); idx += 1
        if channel:
            where_parts.append(f"source_channel = ${idx}")
            params.append(channel); idx += 1
        where_clause = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""
        return await conn.fetchval(f"SELECT COUNT(*) FROM tickets {where_clause}", *params) or 0


async def get_ticket_with_messages(ticket_id: str) -> Optional[dict]:
    """Get full ticket detail including all conversation messages."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        ticket_row = await conn.fetchrow(
            """
            SELECT t.*, c.email as customer_email, c.name as customer_name, c.phone as customer_phone
            FROM tickets t LEFT JOIN customers c ON t.customer_id = c.id
            WHERE t.id = $1
            """,
            uuid.UUID(ticket_id),
        )
        if not ticket_row:
            return None
        ticket = dict(ticket_row)
        msg_rows = await conn.fetch(
            """
            SELECT id, direction, role, content, created_at, latency_ms, channel
            FROM messages WHERE conversation_id = $1 ORDER BY created_at ASC
            """,
            ticket["conversation_id"],
        )
        ticket["messages"] = [dict(m) for m in msg_rows]
        return ticket


async def resolve_ticket(
    ticket_id: str, resolution_notes: Optional[str] = None
) -> None:
    """Mark a ticket as resolved."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE tickets
            SET status = 'resolved', resolved_at = NOW(), resolution_notes = $1
            WHERE id = $2
            """,
            resolution_notes, uuid.UUID(ticket_id),
        )


# ============================================================
# Knowledge Base Operations
# ============================================================

async def search_knowledge_base(
    embedding: list[float],
    threshold: float = 0.8,
    max_results: int = 5,
) -> list[dict]:
    """
    Semantic search over the knowledge base using pgvector cosine similarity.
    Returns results above the similarity threshold, ordered by relevance.
    """
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT
                id,
                title,
                content,
                category,
                1 - (embedding <=> $1::vector) AS similarity
            FROM knowledge_base
            WHERE 1 - (embedding <=> $1::vector) > $2
            ORDER BY embedding <=> $1::vector
            LIMIT $3
            """,
            embedding, threshold, max_results,
        )
        return [dict(r) for r in rows]


async def insert_knowledge_base_entry(
    title: str,
    content: str,
    embedding: list[float],
    category: Optional[str] = None,
) -> dict:
    """Insert a new knowledge base entry with its embedding."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO knowledge_base (title, content, category, embedding)
            VALUES ($1, $2, $3, $4::vector)
            ON CONFLICT DO NOTHING
            RETURNING id, title, category, created_at
            """,
            title, content, category, embedding,
        )
        return dict(row) if row else {}


# ============================================================
# Metrics Operations
# ============================================================

async def record_metric(
    metric_name: str,
    metric_value: float,
    channel: Optional[str] = None,
    dimensions: Optional[dict] = None,
) -> None:
    """Record an agent performance metric."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO agent_metrics (metric_name, metric_value, channel, dimensions)
            VALUES ($1, $2, $3, $4)
            """,
            metric_name, metric_value, channel, json.dumps(dimensions or {}),
        )


async def get_conversation_messages(conversation_id: str, limit: int = 10) -> list[dict]:
    """Fetch the last N messages for a conversation, oldest first."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT role, content, direction, created_at
            FROM messages
            WHERE conversation_id = $1
            ORDER BY created_at DESC
            LIMIT $2
            """,
            uuid.UUID(conversation_id), limit,
        )
        # Reverse so oldest is first (chronological order)
        return [dict(r) for r in reversed(rows)]


async def expire_stale_conversations(hours: int = 72) -> int:
    """
    Auto-resolve conversations with no activity for `hours` hours.
    Called periodically from the worker to prevent conversations staying open forever.
    Returns the number of conversations expired.
    """
    pool = await get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            """
            UPDATE conversations
            SET status = 'auto_resolved', resolution_type = 'auto_resolved', ended_at = NOW()
            WHERE status IN ('active', 'open')
              AND updated_at < NOW() - ($1 * INTERVAL '1 hour')
            """,
            hours,
        )
        count = int(result.split()[-1])
        if count:
            logger.info("stale_conversations_expired", count=count, hours=hours)
        return count


async def message_exists_by_channel_id(channel_message_id: str) -> bool:
    """Check if a message with this channel_message_id already exists (dedup)."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT id FROM messages WHERE channel_message_id = $1 LIMIT 1",
            channel_message_id,
        )
        return row is not None
