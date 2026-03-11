"""
FastAPI application entry point for Customer Success FTE.
All routes are registered here:
  POST /webhooks/gmail      — Gmail Pub/Sub push notification
  POST /webhooks/whatsapp   — Twilio WhatsApp webhook
  POST /webhooks/twilio     — alias for /webhooks/whatsapp
  POST /support/submit      — Web form submission
  GET  /support/ticket/{id} — Web form ticket status + response
  GET  /support/status/{id} — alias for /support/ticket/{id}
  GET  /health              — Health check
  GET  /metrics/channels    — Channel performance metrics (24h)
  GET  /tickets             — List tickets with optional filters
  GET  /tickets/summary     — Quick ticket count summary
  GET  /tickets/{id}/detail — Full ticket + messages
  GET  /customers/lookup    — Customer lookup by email/phone
"""

from __future__ import annotations

import math
import os
import time
import structlog
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, EmailStr, Field, field_validator
from dotenv import load_dotenv

load_dotenv()

logger = structlog.get_logger(__name__)


# ============================================================
# Lifespan (startup / shutdown)
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("app_starting", env=os.environ.get("ENVIRONMENT", "development"))

    from database.connection import init_pool
    await init_pool()
    logger.info("db_pool_ready")

    try:
        from kafka.producer import init_producer
        await init_producer()
        logger.info("kafka_producer_ready")
    except Exception as exc:
        logger.warning("kafka_unavailable", error=str(exc))

    from embeddings.bge_embeddings import get_model
    get_model()
    logger.info("embedding_model_ready")

    yield

    logger.info("app_shutting_down")
    from database.connection import close_pool
    await close_pool()
    try:
        from kafka.producer import close_producer
        await close_producer()
    except Exception:
        pass


# ============================================================
# App + Middleware
# ============================================================

app = FastAPI(
    title="Customer Success FTE",
    description="24/7 AI customer support agent — Gmail, WhatsApp, Web Form",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration_ms = int((time.time() - start) * 1000)
    logger.info(
        "http_request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=duration_ms,
    )
    return response


# ============================================================
# Health
# ============================================================

@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "service": "customer-success-fte"}


# ============================================================
# Webhook Routes — Channel Intake Layer
# POST /webhooks/gmail  : Gmail Pub/Sub notification
# POST /webhooks/whatsapp : Twilio WhatsApp
# ============================================================

@app.post("/webhooks/gmail", tags=["webhooks"])
async def gmail_webhook(request: Request, token: Optional[str] = Query(None)):
    """
    Receive Gmail Pub/Sub push notification.
    Requires ?token=<PUBSUB_VERIFICATION_TOKEN> query param when token is configured.
    Normalizes email → publishes to fte.tickets.incoming.
    Returns 200 immediately to prevent Pub/Sub redelivery.
    """
    pubsub_token = os.environ.get("PUBSUB_VERIFICATION_TOKEN", "")
    if pubsub_token and token != pubsub_token:
        logger.warning("gmail_webhook_unauthorized", remote=request.client.host if request.client else "unknown")
        return JSONResponse({"status": "unauthorized"}, status_code=401)

    from channels.gmail_handler import handle_gmail_webhook

    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"status": "ignored", "reason": "invalid_json"})

    result = await handle_gmail_webhook(body)
    return JSONResponse(result)


async def _handle_whatsapp(request: Request) -> Response:
    """
    Parse Twilio WhatsApp form data → publish to fte.tickets.incoming.
    Validates X-Twilio-Signature before processing to reject spoofed requests.
    Returns empty TwiML so Twilio doesn't auto-reply.
    """
    from channels.whatsapp_handler import handle_whatsapp_webhook, validate_twilio_signature

    try:
        form = await request.form()
        form_data = dict(form)
    except Exception:
        return JSONResponse({"status": "ignored"})

    # Validate Twilio signature when both auth token and public webhook URL are configured.
    # TWILIO_WEBHOOK_URL must be the exact URL registered in the Twilio console (e.g. ngrok URL).
    # If either is absent, validation is skipped (safe for local/dev; set both in production).
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN", "")
    webhook_url = os.environ.get("TWILIO_WEBHOOK_URL", "")
    if auth_token and webhook_url:
        signature = request.headers.get("X-Twilio-Signature", "")
        if not validate_twilio_signature(signature, webhook_url, form_data, auth_token):
            logger.warning("twilio_signature_invalid", remote=request.client.host if request.client else "unknown")
            return Response(status_code=403)

    await handle_whatsapp_webhook(form_data)
    return Response(
        content='<?xml version="1.0" encoding="UTF-8"?><Response></Response>',
        media_type="application/xml",
    )


@app.post("/webhooks/whatsapp", tags=["webhooks"])
async def whatsapp_webhook(request: Request):
    """Receive Twilio WhatsApp webhook."""
    return await _handle_whatsapp(request)


@app.post("/webhooks/twilio", tags=["webhooks"])
async def twilio_webhook(request: Request):
    """Alias for /webhooks/whatsapp."""
    return await _handle_whatsapp(request)


# ============================================================
# Web Form Routes
# POST /support/submit        — submit form, returns ticket_id
# GET  /support/ticket/{id}   — poll for agent response
# GET  /support/status/{id}   — alias
# ============================================================

class SupportFormSubmission(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    whatsapp: Optional[str] = Field(None, description="WhatsApp number for cross-channel identity (e.g. +923001234567)")
    subject: str = Field(..., min_length=1, max_length=500)
    message: str = Field(..., min_length=10, max_length=5000)
    category: Optional[str] = Field(default="general")

    @field_validator("message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Message cannot be empty or whitespace only")
        return v.strip()

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        return v.strip()


@app.post("/support/submit", tags=["web-form"])
async def submit_support_form(submission: SupportFormSubmission):
    """
    Accept web form submission → publish to fte.tickets.incoming.
    Returns ticket_id for polling.
    """
    from channels.web_form_handler import handle_web_form_submission

    logger.info("web_form_submitted", email=submission.email, subject=submission.subject[:50])
    try:
        result = await handle_web_form_submission(submission)
        return result
    except Exception as exc:
        logger.error("web_form_error", error=str(exc), exc_info=True)
        raise HTTPException(status_code=500, detail="Internal processing error. Please try again.")


async def _ticket_status(ticket_id: str) -> dict:
    from channels.web_form_handler import get_ticket_response
    result = await get_ticket_response(ticket_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@app.get("/support/ticket/{ticket_id}", tags=["web-form"])
async def get_ticket(ticket_id: str):
    """Poll for agent response on a submitted web form ticket."""
    return await _ticket_status(ticket_id)


@app.get("/support/status/{ticket_id}", tags=["web-form"])
async def get_ticket_status(ticket_id: str):
    """Alias for /support/ticket/{ticket_id}."""
    return await _ticket_status(ticket_id)


# ============================================================
# Analytics Routes
# ============================================================

def _serialize(obj):
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    if hasattr(obj, "__str__") and not isinstance(obj, (str, int, float, bool, type(None))):
        return str(obj)
    return obj


@app.get("/metrics/channels", tags=["analytics"])
async def channel_metrics():
    """Channel performance metrics — last 24 hours."""
    from database.connection import get_pool
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT
                initial_channel AS channel,
                COUNT(*) AS total_conversations,
                AVG(sentiment_score) AS avg_sentiment,
                COUNT(*) FILTER (WHERE status = 'escalated') AS escalations
            FROM conversations
            WHERE started_at > NOW() - INTERVAL '24 hours'
            GROUP BY initial_channel
        """)
    result = {}
    for row in rows:
        ch = row["channel"]
        total = row["total_conversations"]
        result[ch] = {
            "total_conversations": total,
            "avg_sentiment": round(float(row["avg_sentiment"] or 0), 2),
            "escalations": row["escalations"],
            "escalation_rate": round(row["escalations"] / total * 100 if total else 0, 1),
        }
    for ch in ["email", "whatsapp", "web_form"]:
        result.setdefault(ch, {"total_conversations": 0, "avg_sentiment": 0, "escalations": 0, "escalation_rate": 0})
    return result


@app.get("/tickets/summary", tags=["analytics"])
async def tickets_summary():
    """Quick count summary: total, open, resolved, escalated."""
    from database.connection import get_pool
    pool = await get_pool()
    async with pool.acquire() as conn:
        total     = await conn.fetchval("SELECT COUNT(*) FROM tickets") or 0
        resolved  = await conn.fetchval("SELECT COUNT(*) FROM tickets WHERE status='resolved'") or 0
        escalated = await conn.fetchval("SELECT COUNT(*) FROM tickets WHERE status='escalated'") or 0
        open_cnt  = await conn.fetchval("SELECT COUNT(*) FROM tickets WHERE status='open'") or 0
        avg_rt    = await conn.fetchval(
            "SELECT AVG(metric_value) FROM agent_metrics WHERE metric_name='response_time'"
        )
    return {
        "total": total,
        "resolved": resolved,
        "escalated": escalated,
        "open": open_cnt,
        "pending": max(total - resolved - escalated - open_cnt, 0),
        "avg_response_time_s": round(float(avg_rt or 0), 2),
    }


@app.get("/tickets", tags=["analytics"])
async def list_tickets(
    status: Optional[str] = Query(None, description="open | resolved | escalated"),
    channel: Optional[str] = Query(None, description="email | whatsapp | web_form"),
    limit: int = Query(50, le=100),
    offset: int = Query(0),
):
    """List tickets with customer info, newest first."""
    from database.connection import get_pool
    pool = await get_pool()
    async with pool.acquire() as conn:
        where_parts, params = [], []
        idx = 1
        if status:
            where_parts.append(f"t.status = ${idx}"); params.append(status); idx += 1
        if channel:
            where_parts.append(f"t.source_channel = ${idx}"); params.append(channel); idx += 1
        where = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""
        params += [limit, offset]
        rows = await conn.fetch(f"""
            SELECT
                t.id, t.source_channel, t.status, t.priority, t.category,
                t.created_at, t.resolved_at, t.resolution_notes,
                c.email AS customer_email, c.name AS customer_name, c.phone AS customer_phone,
                (SELECT content FROM messages WHERE conversation_id = t.conversation_id
                 AND direction='inbound' ORDER BY created_at LIMIT 1) AS first_message,
                (SELECT content FROM messages WHERE conversation_id = t.conversation_id
                 AND direction='outbound' ORDER BY created_at LIMIT 1) AS agent_response,
                (SELECT latency_ms FROM messages WHERE conversation_id = t.conversation_id
                 AND direction='outbound' ORDER BY created_at LIMIT 1) AS response_time_ms
            FROM tickets t
            LEFT JOIN customers c ON t.customer_id = c.id
            {where}
            ORDER BY t.created_at DESC
            LIMIT ${idx} OFFSET ${idx + 1}
        """, *params)
        total = await conn.fetchval(
            f"SELECT COUNT(*) FROM tickets t {where}", *params[:-2]
        ) or 0
    tickets = [{k: _serialize(v) for k, v in dict(r).items()} for r in rows]
    return {
        "tickets": tickets,
        "total": total,
        "pages": math.ceil(total / limit) if limit else 1,
        "page": math.floor(offset / limit) + 1 if limit else 1,
    }


class TicketStatusUpdate(BaseModel):
    status: str = Field(..., description="open | resolved | escalated | closed")
    resolution_notes: Optional[str] = Field(None, description="Optional note for resolution")

    @field_validator("status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        allowed = {"open", "resolved", "escalated", "closed"}
        if v not in allowed:
            raise ValueError(f"status must be one of {allowed}")
        return v


@app.patch("/tickets/{ticket_id}/status", tags=["tickets"])
async def update_ticket_status(ticket_id: str, body: TicketStatusUpdate):
    """
    Update ticket status. Used by human agents to resolve, close, or reopen tickets.
    Also reopens the linked conversation when a resolved ticket is reopened.
    """
    from database import queries as db_q
    ticket = await db_q.update_ticket_status(
        ticket_id=ticket_id,
        status=body.status,
        resolution_notes=body.resolution_notes,
    )
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    # Sync conversation status with ticket status
    from database.connection import get_pool
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT conversation_id FROM tickets WHERE id = $1", ticket_id
        )
        if row and row["conversation_id"]:
            conv_id = str(row["conversation_id"])
            if body.status in ("resolved", "closed"):
                await db_q.resolve_conversation(conv_id, body.status)
            elif body.status == "escalated":
                await db_q.escalate_conversation(conv_id, escalated_to="human-agent")
            elif body.status == "open":
                await db_q.reopen_conversation(conv_id)

    logger.info("ticket_status_updated", ticket_id=ticket_id, status=body.status)
    return {**{k: _serialize(v) for k, v in ticket.items()}, "message": f"Ticket {body.status}"}


@app.get("/tickets/{ticket_id}/detail", tags=["analytics"])
async def get_ticket_detail(ticket_id: str):
    """Full ticket detail with all conversation messages."""
    from database.connection import get_pool
    pool = await get_pool()
    async with pool.acquire() as conn:
        ticket_row = await conn.fetchrow("""
            SELECT t.*, c.email AS customer_email, c.name AS customer_name, c.phone AS customer_phone
            FROM tickets t LEFT JOIN customers c ON t.customer_id = c.id
            WHERE t.id = $1
        """, ticket_id)
        if not ticket_row:
            raise HTTPException(status_code=404, detail="Ticket not found")
        ticket = {k: _serialize(v) for k, v in dict(ticket_row).items()}
        msg_rows = await conn.fetch("""
            SELECT id, direction, role, content, created_at, latency_ms, channel
            FROM messages WHERE conversation_id = $1 ORDER BY created_at ASC
        """, ticket["conversation_id"])
        ticket["messages"] = [{k: _serialize(v) for k, v in dict(m).items()} for m in msg_rows]
    return ticket


@app.get("/customers/lookup", tags=["analytics"])
async def lookup_customer(
    email: Optional[str] = Query(None),
    phone: Optional[str] = Query(None),
):
    """Look up a customer by email or phone; returns profile + counts."""
    if not email and not phone:
        raise HTTPException(status_code=400, detail="Provide email or phone")
    from database import queries as db
    from database.connection import get_pool

    customer = None
    if email:
        customer = await db.get_customer_by_email(email)
    if not customer and phone:
        customer = await db.get_customer_by_phone(phone)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    pool = await get_pool()
    async with pool.acquire() as conn:
        conv_count = await conn.fetchval(
            "SELECT COUNT(*) FROM conversations WHERE customer_id = $1", customer["id"]
        )
        ticket_count = await conn.fetchval(
            "SELECT COUNT(*) FROM tickets WHERE customer_id = $1", customer["id"]
        )
    return {
        "id": str(customer["id"]),
        "email": customer.get("email"),
        "phone": customer.get("phone"),
        "name": customer.get("name"),
        "created_at": _serialize(customer.get("created_at", "")),
        "conversations": conv_count or 0,
        "tickets": ticket_count or 0,
    }
