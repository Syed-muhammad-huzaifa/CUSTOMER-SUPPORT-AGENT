"""
Tests for the Customer Success FTE Agent.
Tests: tool execution order, tool behavior, agent initialization.
"""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ============================================================
# Agent initialization
# ============================================================

def test_build_agent_returns_agent_instance():
    """Agent builds with correct name and tools."""
    with patch("agent.customer_success_agent._get_groq_model", return_value="llama-3.1-8b-instant"):
        from agent.customer_success_agent import build_agent
        agent = build_agent()
        assert agent.name == "FlowForge Customer Success Agent"
        tool_names = [t.name for t in agent.tools]
        assert "create_ticket" in tool_names
        assert "send_response" in tool_names
        assert "escalate_to_human" in tool_names
        assert "search_knowledge_base" in tool_names
        assert "get_customer_history" in tool_names
        assert "identify_customer" in tool_names


def test_required_tools_count():
    """Agent has exactly 6 tools as specified."""
    with patch("agent.customer_success_agent._get_groq_model", return_value="llama-3.1-8b-instant"):
        from agent.customer_success_agent import build_agent
        agent = build_agent()
        assert len(agent.tools) == 6


# ============================================================
# Tool: create_ticket
# ============================================================

@pytest.mark.asyncio
async def test_create_ticket_returns_ticket_id():
    mock_ticket = {"id": "ticket-uuid-123", "status": "open"}
    ctx = MagicMock()
    ctx.tool_name = "create_ticket"
    with patch("agent.tools.db") as mock_db:
        mock_db.create_ticket = AsyncMock(return_value=mock_ticket)
        from agent.tools import create_ticket
        result = await create_ticket.on_invoke_tool(
            ctx,
            '{"customer_id": "cust-1", "issue_summary": "Cannot login", '
            '"channel": "web_form", "conversation_id": "conv-1"}',
        )
        assert "ticket-uuid-123" in result
        assert "open" in result


# ============================================================
# Tool: search_knowledge_base
# ============================================================

@pytest.mark.asyncio
async def test_search_knowledge_base_returns_results():
    mock_embedding = [0.1] * 384
    mock_results = [
        {"title": "Login Issues", "content": "Reset password at...", "category": "technical", "similarity": 0.92}
    ]
    ctx = MagicMock()
    ctx.tool_name = "search_knowledge_base"
    with patch("agent.tools.embed_query", return_value=mock_embedding):
        with patch("agent.tools.db") as mock_db:
            mock_db.search_knowledge_base = AsyncMock(return_value=mock_results)
            from agent.tools import search_knowledge_base
            result = await search_knowledge_base.on_invoke_tool(
                ctx, '{"query": "How do I reset my password?"}'
            )
            assert "Login Issues" in result
            assert "count" in result


@pytest.mark.asyncio
async def test_search_knowledge_base_retries_on_empty():
    """Falls back to lower threshold when first search returns nothing."""
    mock_embedding = [0.1] * 384
    ctx = MagicMock()
    ctx.tool_name = "search_knowledge_base"
    with patch("agent.tools.embed_query", return_value=mock_embedding):
        with patch("agent.tools.db") as mock_db:
            mock_db.search_knowledge_base = AsyncMock(side_effect=[[], []])
            from agent.tools import search_knowledge_base
            result = await search_knowledge_base.on_invoke_tool(
                ctx, '{"query": "obscure question"}'
            )
            assert mock_db.search_knowledge_base.call_count == 2
            assert '"count": 0' in result


# ============================================================
# Tool: send_response (must format for channel)
# ============================================================

@pytest.mark.asyncio
async def test_send_response_email_adds_signature():
    ctx = MagicMock()
    ctx.tool_name = "send_response"
    with patch("agent.tools.db") as mock_db:
        mock_db.create_message = AsyncMock(return_value={})
        from agent.tools import send_response
        result = await send_response.on_invoke_tool(
            ctx,
            '{"response_text": "Here is how to fix it.", "channel": "email", '
            '"conversation_id": "conv-1", "customer_name": "Alice"}',
        )
        assert "FlowForge AI Support Team" in result
        assert "Dear Alice" in result


@pytest.mark.asyncio
async def test_send_response_whatsapp_short():
    ctx = MagicMock()
    ctx.tool_name = "send_response"
    with patch("agent.tools.db") as mock_db:
        mock_db.create_message = AsyncMock(return_value={})
        from agent.tools import send_response
        result = await send_response.on_invoke_tool(
            ctx,
            '{"response_text": "Quick fix: restart app.", "channel": "whatsapp", '
            '"conversation_id": "conv-1"}',
        )
        import json
        parsed = json.loads(result)
        assert parsed["channel"] == "whatsapp"
        assert len(parsed["message_parts"]) >= 1


# ============================================================
# Tool: escalate_to_human
# ============================================================

@pytest.mark.asyncio
async def test_escalate_to_human_publishes_event():
    ctx = MagicMock()
    ctx.tool_name = "escalate_to_human"
    with patch("agent.tools.db") as mock_db:
        mock_db.escalate_conversation = AsyncMock()
        with patch("kafka.producer.publish", new_callable=AsyncMock):
            from agent.tools import escalate_to_human
            result = await escalate_to_human.on_invoke_tool(
                ctx,
                '{"ticket_id": "t-1", "conversation_id": "c-1", '
                '"reason": "explicit_human_request", "urgency": "high"}',
            )
            assert "escalated" in result
            mock_db.escalate_conversation.assert_called_once()
