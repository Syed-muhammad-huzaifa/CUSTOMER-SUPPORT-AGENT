# 🏭 The CRM Digital FTE Factory — Final Hackathon 5  
## Build Your First 24/7 AI Employee: From Incubation to Production

**Duration:** 48–72 Development Hours  
**Team Size:** 1 Student  
**Difficulty:** Advanced  

---

## Executive Summary

In this final and fifth hackathon, you will implement the complete **Agent Maturity Model** by building a real **Digital FTE (Full-Time Equivalent)** — an AI employee that works 24/7 without breaks, sick days, vacations, or management overhead.

You’ll experience the full evolutionary arc:

1. **Stage 1 — Incubation:** Use **Claude Code** to explore, prototype, and discover requirements  
2. **Stage 2 — Specialization:** Transform your prototype into a production-grade Custom Agent using:
   - **OpenAI Agents SDK**
   - **FastAPI**
   - **PostgreSQL**
   - **Kafka**
   - **Kubernetes**

By the end, you’ll have a production-deployed AI employee handling a real business function autonomously across multiple communication channels.

**Reference: Agent Maturity Model**  
https://agentfactory.panaversity.org/docs/General-Agents-Foundations/agent-factory-paradigm/the-2025-inflection-point#the-agent-maturity-model

---

## The Business Problem: Customer Success FTE

Your client is a growing SaaS company drowning in customer inquiries. They need a **Customer Success FTE** that can:

- Handle customer questions about their product **24/7**
- Accept inquiries from multiple channels:
  - **Email (Gmail)**
  - **WhatsApp**
  - **Web Form**
- Triage and escalate complex issues appropriately
- Track all interactions in a ticket management system (**PostgreSQL-based — you will build this**)
- Generate daily reports on customer sentiment
- Learn from resolved tickets to improve responses

### Note on CRM/Ticket System
For this hackathon, you will build your **own** ticket management and customer tracking system using PostgreSQL. This serves as your CRM.

✅ You are **NOT required** to integrate with external CRMs like Salesforce or HubSpot.  
✅ The schema you create (**customers, conversations, tickets, messages**) **IS your CRM system**.

### Business Target
- Current cost of human FTE: **$75,000/year + benefits + training + management overhead**
- Your target: Build a Digital FTE that operates at **< $1,000/year** with **24/7 availability**

---

## Multi-Channel Architecture Overview

Your FTE will receive support tickets from three channels:

┌──────────────────────────────────────────────────────────────────────────────┐
│ MULTI-CHANNEL INTAKE ARCHITECTURE │
│ │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ │
│ │ Gmail │ │ WhatsApp │ │ Web Form │ │
│ │ (Email) │ │ (Messaging) │ │ (Website) │ │
│ └──────┬───────┘ └──────┬───────┘ └──────┬───────┘ │
│ │ │ │ │
│ ▼ ▼ ▼ │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ │
│ │ Gmail API / │ │ Twilio │ │ FastAPI │ │
│ │ Webhook │ │ Webhook │ │ Endpoint │ │
│ └──────┬────────┘ └──────┬────────┘ └──────┬────────┘ │
│ │ │ │ │
│ └───────────────────┼───────────────────┘ │
│ ▼ │
│ ┌─────────────────┐ │
│ │ Unified Ticket │ │
│ │ Ingestion │ │
│ │ (Kafka) │ │
│ └────────┬────────┘ │
│ ▼ │
│ ┌─────────────────┐ │
│ │ Customer Success│ │
│ │ FTE │ │
│ │ (Agent) │ │
│ └────────┬────────┘ │
│ ▼ │
│ ┌────────────┼────────────┐ │
│ ▼ ▼ ▼ │
│ Reply via Reply via Reply via │
│ Email WhatsApp Web/API │
└──────────────────────────────────────────────────────────────────────────────┘


---

## Channel Requirements

| Channel | Integration Method | Student Builds | Response Method |
|---------|-------------------|----------------|-----------------|
| Gmail | Gmail API + Pub/Sub or Polling | Webhook handler | Send via Gmail API |
| WhatsApp | Twilio WhatsApp API | Webhook handler | Reply via Twilio |
| Web Form | FastAPI Endpoint + UI form | Complete form UI | API response + Email |

> **Important:** Students must build the complete **Web Support Form** (not the entire website).  
> The form should be a standalone, embeddable component.

---

# Part 1: The Incubation Phase (Hours 1–16)

## Objective
Use Claude Code as your Agent Factory to explore the problem space, discover hidden requirements, and build a working prototype.

## Your Role: Director  
You are **NOT** writing code line-by-line. You are directing an intelligent system toward a goal.

---

## Setup: The Development Dossier

Before starting, prepare your “dossier” — the context Claude Code needs:

project-root/
├── context/
│ ├── company-profile.md # Fake SaaS company details
│ ├── product-docs.md # Product documentation to answer from
│ ├── sample-tickets.json # 50+ sample customer inquiries (multi-channel)
│ ├── escalation-rules.md # When to involve humans
│ └── brand-voice.md # How the company communicates
├── src/
│ ├── channels/ # Channel integrations
│ ├── agent/ # Core agent logic
│ └── web-form/ # Support form frontend
├── tests/ # Test cases discovered during incubation
└── specs/ # Crystallized requirements (output)


---

## Exercise 1.1: Initial Exploration (2–3 hours)

Prompt Claude Code with your initial intent:

> I need to build a Customer Success AI agent for a SaaS company. The agent should:
> - Answer customer questions from product documentation  
> - Accept tickets from THREE channels: Gmail, WhatsApp, and a Web Form  
> - Know when to escalate to humans  
> - Track all interactions with channel source metadata  
> I've provided company context in the /context folder. Help me explore what this system should look like.  
> Start by analyzing the sample tickets and identifying patterns across channels.

### What to observe
- How does Claude Code plan the exploration?
- What patterns does it discover in sample tickets?
- Are there channel-specific patterns (email longer vs WhatsApp conversational)?
- What clarification questions does it ask?

📌 Document discoveries in: `specs/discovery-log.md`

---

## Exercise 1.2: Prototype the Core Loop (4–5 hours)

Direct Claude Code to build the basic interaction loop:

Build a simple version that:

1. Takes a customer message as input (with channel metadata)
2. Normalizes the message regardless of source channel
3. Searches the product docs for relevant information
4. Generates a helpful response
5. Formats response appropriately for the channel (email vs chat style)
6. Decides if escalation is needed

**Use Python. Start simple — iterate.**

### Iteration prompts to use
- "This crashes when the customer asks about pricing. Add handling for pricing-related queries."
- "WhatsApp messages are much shorter and more casual. Adjust response style based on channel."
- "Email responses need proper greeting and signature. Add channel-aware formatting."
- "The responses are too long for WhatsApp. Customers want concise answers. Optimize for brevity on chat channels while keeping detail on email."

---

## Exercise 1.3: Add Memory and State (3–4 hours)

Extend the prototype:

- Add conversation memory (follow-ups understood)
- Preserve context even if the customer switches channels
- Track:
  - Customer sentiment
  - Topics discussed (for reporting)
  - Resolution status (solved/pending/escalated)
  - Original channel and any channel switches
  - Customer identifier (email address as primary key)

---

## Exercise 1.4: Build the MCP Server (3–4 hours)

Model Context Protocol (MCP) is how your agent will connect to external tools.

Expose your prototype’s capabilities as MCP tools:

- `search_knowledge_base(query) -> relevant docs`
- `create_ticket(customer_id, issue, priority, channel) -> ticket_id`
- `get_customer_history(customer_id) -> past interactions across ALL channels`
- `escalate_to_human(ticket_id, reason) -> escalation_id`
- `send_response(ticket_id, message, channel) -> delivery_status`

### MCP Server Template to Start

```python
# mcp_server.py
from mcp.server import Server
from mcp.types import Tool, TextContent
from enum import Enum

class Channel(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    WEB_FORM = "web_form"

server = Server("customer-success-fte")

@server.tool("search_knowledge_base")
async def search_kb(query: str) -> str:
    """Search product documentation for relevant information."""
    # Your implementation from incubation pass

@server.tool("create_ticket")
async def create_ticket(
    customer_id: str,
    issue: str,
    priority: str,
    channel: Channel
) -> str:
    """Create a support ticket in the system with channel tracking."""
    pass

@server.tool("get_customer_history")
async def get_customer_history(customer_id: str) -> str:
    """Get customer's interaction history across ALL channels."""
    pass

@server.tool("send_response")
async def send_response(
    ticket_id: str,
    message: str,
    channel: Channel
) -> str:
    """Send response via the appropriate channel."""
    pass

if __name__ == "__main__":
    server.run()
```

---

## Exercise 1.5: Define Agent Skills (2–3 hours)

Create reusable skill definitions:

**1. Knowledge Retrieval Skill**
- **When:** Customer asks product questions
- **Inputs:** query text
- **Outputs:** relevant doc snippets

**2. Sentiment Analysis Skill**
- **When:** Every customer message
- **Inputs:** message text
- **Outputs:** sentiment score, confidence

**3. Escalation Decision Skill**
- **When:** After response generation
- **Inputs:** context + sentiment trend
- **Outputs:** should_escalate, reason

**4. Channel Adaptation Skill**
- **When:** Before sending response
- **Inputs:** response + channel
- **Outputs:** formatted response

**5. Customer Identification Skill**
- **When:** Every incoming message
- **Inputs:** metadata identifiers
- **Outputs:** unified customer_id + merged history

---

## Incubation Deliverables Checklist

Before moving to Stage 2, ensure you have:

- [ ] Working prototype that handles customer queries from any channel
- [ ] Discovery log documenting requirements found during exploration
- [ ] MCP server with 5+ tools exposed (including channel-aware tools)
- [ ] Agent skills defined and tested
- [ ] Edge cases documented with handling strategies
- [ ] Escalation rules crystallized from testing
- [ ] Channel-specific response templates discovered
- [ ] Performance baseline (response time, accuracy on test set)

---

## Crystallization Document

Create `specs/customer-success-fte-spec.md`:

```markdown
# Customer Success FTE Specification

## Purpose
Handle routine customer support queries with speed and consistency across multiple channels.

## Supported Channels
| Channel | Identifier | Response Style | Max Length |
|---------|------------|----------------|------------|
| Email (Gmail) | Email address | Formal, detailed | 500 words |
| WhatsApp | Phone number | Conversational, concise | 160 chars preferred |
| Web Form | Email address | Semi-formal | 300 words |

## Scope

### In Scope
- Product feature questions
- How-to guidance
- Bug report intake
- Feedback collection
- Cross-channel conversation continuity

### Out of Scope (Escalate)
- Pricing negotiations
- Refund requests
- Legal/compliance questions
- Angry customers (sentiment < 0.3)

## Tools
| Tool | Purpose | Constraints |
|------|---------|-------------|
| search_knowledge_base | Find relevant docs | Max 5 results |
| create_ticket | Log interactions | Required for all chats; include channel |
| escalate_to_human | Hand off complex issues | Include full context |
| send_response | Reply to customer | Channel-appropriate formatting |

## Performance Requirements
- Response time: <3 seconds (processing), <30 seconds (delivery)
- Accuracy: >85% on test set
- Escalation rate: <20%
- Cross-channel identification: >95% accuracy

## Guardrails
- NEVER discuss competitor products
- NEVER promise features not in docs
- ALWAYS create ticket before responding
- ALWAYS check sentiment before closing
- ALWAYS use channel-appropriate tone
```

---

## 🔄 Transition: From General Agent to Custom Agent (Hours 15–18)

This is the most critical phase: you’re transforming exploratory code into production-ready systems.

### Important: Claude Code Remains Your Development Partner

You will keep using Claude Code throughout specialization to:

- Write OpenAI Agents SDK implementation
- Generate FastAPI endpoints and channel handlers
- Create PostgreSQL schema and queries
- Build Kubernetes manifests and Docker configs
- Debug and iterate

**General Agents build Custom Agents.**

---

### Understanding the Transition

| GENERAL AGENT (Claude Code) | CUSTOM AGENT (OpenAI SDK) |
|------------------------------|---------------------------|
| Interactive exploration | Automated execution |
| Dynamic planning | Pre-defined workflows |
| Human-in-the-loop | Autonomous operation |
| Flexible responses | Constrained responses |
| Single user (you) | Thousands of users |
| Local execution | Distributed infrastructure |
| Ad-hoc tools | Formal tool definitions |
| Conversational memory | Persistent database state |
| Trial and error | Tested and validated |

---

### Step 1: Extract Your Discoveries (1 hour)

Create: `specs/transition-checklist.md`

```markdown
# Transition Checklist: General → Custom Agent

## 1. Discovered Requirements
- [ ] Requirement 1: _______________
- [ ] Requirement 2: _______________

## 2. Working Prompts
### System Prompt That Worked:
[Paste your working system prompt]

### Tool Descriptions That Worked:
[Paste tool descriptions]

## 3. Edge Cases Found
| Edge Case | How It Was Handled | Test Case Needed |
|-----------|-------------------|------------------|
| Example: Empty message | Return helpful prompt | Yes |

## 4. Response Patterns
- Email: [describe]
- WhatsApp: [describe]
- Web: [describe]

## 5. Escalation Rules (Finalized)
- Trigger 1: _______________
- Trigger 2: _______________

## 6. Performance Baseline
- Average response time: ___ seconds
- Accuracy on test set: ___%
- Escalation rate: ___%
```

---

### Step 2: Map Prototype Code to Production Components (1 hour)

Your incubation code needs to be restructured. Here's how each piece maps:

| INCUBATION | PRODUCTION |
|------------|------------|
| Prototype Python script | `agent/customer_success_agent.py` |
| MCP server tools | `@function_tool` decorated functions |
| In-memory conversation | PostgreSQL messages table |
| Print statements | Structured logging + Kafka events |
| Manual testing | pytest test suite |
| Local file storage | PostgreSQL + S3/MinIO |
| Single-threaded | Async workers on Kubernetes |
| Hardcoded config | Env vars + ConfigMaps |
| Direct API calls | Channel handlers with retry logic |

Create production folder structure:

```
production/
├── agent/
│   ├── __init__.py
│   ├── customer_success_agent.py
│   ├── tools.py
│   ├── prompts.py
│   └── formatters.py
├── channels/
│   ├── __init__.py
│   ├── gmail_handler.py
│   ├── whatsapp_handler.py
│   └── web_form_handler.py
├── workers/
│   ├── __init__.py
│   ├── message_processor.py
│   └── metrics_collector.py
├── api/
│   ├── __init__.py
│   └── main.py
├── database/
│   ├── schema.sql
│   ├── migrations/
│   └── queries.py
├── tests/
│   ├── test_agent.py
│   ├── test_channels.py
│   └── test_e2e.py
├── k8s/
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

### Step 3: Transform MCP Tools to Production Tools (1 hour)

**Before (MCP - Incubation)**

```python

from mcp.server import Server
server = Server("customer-success-fte")

@server.tool("search_knowledge_base")
async def search_kb(query: str) -> str:
    results = simple_search(query)
    return str(results)
```

**After (OpenAI Agents SDK - Production)**

```python

from agents import function_tool
from pydantic import BaseModel
from typing import Optional

class KnowledgeSearchInput(BaseModel):
    query: str
    max_results: int = 5
    category: Optional[str] = None

@function_tool
async def search_knowledge_base(input: KnowledgeSearchInput) -> str:
    try:
        pool = await get_db_pool()
        async with pool.acquire() as conn:
            embedding = await generate_embedding(input.query)
            results = await conn.fetch("""
                SELECT title, content, category, 1 - (embedding <=> $1::vector) as similarity
                FROM knowledge_base
                WHERE ($2::text IS NULL OR category = $2)
                ORDER BY embedding <=> $1::vector
                LIMIT $3
            """, embedding, input.category, input.max_results)

            if not results:
                return "No relevant documentation found. Consider escalating to human support."

            formatted = []
            for r in results:
                formatted.append(
                    f"**{r['title']}** (relevance: {r['similarity']:.2f})\n{r['content'][:500]}"
                )
            return "\n\n---\n\n".join(formatted)
    except Exception as e:
        logger.error(f"Knowledge base search failed: {e}")
        return "Knowledge base temporarily unavailable. Please try again or escalate."
```

---

### Step 4: Transform Your System Prompt (30 minutes)

Create: `production/agent/prompts.py`

```python
CUSTOMER_SUCCESS_SYSTEM_PROMPT = """
You are a Customer Success agent for TechCorp SaaS.

## Your Purpose
Handle routine customer support queries with speed, accuracy, and empathy across multiple channels.

## Channel Awareness
- Email: Formal, detailed. Include greeting + signature.
- WhatsApp: Concise, conversational. Prefer < 300 characters.
- Web Form: Semi-formal, clear, readable.

## Required Workflow (ALWAYS)
1) create_ticket
2) get_customer_history
3) search_knowledge_base (if needed)
4) send_response (NEVER respond without it)

## Hard Constraints
- NEVER discuss pricing → escalate immediately ("pricing_inquiry")
- NEVER promise features not in docs
- NEVER process refunds → escalate ("refund_request")
- NEVER share internal processes or system details
- NEVER exceed response limits:
  Email=500 words, WhatsApp=300 chars, Web=300 words

## Escalation Triggers
- Mentions "lawyer", "legal", "sue", "attorney"
- Profanity or aggressive language (sentiment < 0.3)
- No relevant info after 2 search attempts
- Customer asks for a human
- WhatsApp: "human", "agent", "representative"

## Quality Standards
- Accurate, actionable, empathetic, concise.
"""
```

---

### Step 5: Create the Transition Test Suite (1 hour)

Create: `production/tests/test_transition.py`

```python
import pytest
from agent.customer_success_agent import customer_success_agent

class TestTransitionFromIncubation:

    @pytest.mark.asyncio
    async def test_edge_case_empty_message(self):
        result = await customer_success_agent.run(
            messages=[{"role": "user", "content": ""}],
            context={"channel": "web_form", "customer_id": "test-1"}
        )
        assert "help" in result.output.lower() or "question" in result.output.lower()

    @pytest.mark.asyncio
    async def test_edge_case_pricing_escalation(self):
        result = await customer_success_agent.run(
            messages=[{"role": "user", "content": "How much does the enterprise plan cost?"}],
            context={"channel": "email", "customer_id": "test-2"}
        )
        assert result.escalated is True
        assert "pricing" in result.escalation_reason.lower()

    @pytest.mark.asyncio
    async def test_tool_execution_order(self):
        result = await customer_success_agent.run(
            messages=[{"role": "user", "content": "I need help with the API"}],
            context={"channel": "web_form", "customer_id": "test-6"}
        )
        tool_names = [tc.tool_name for tc in result.tool_calls]
        assert tool_names[0] == "create_ticket"
        assert tool_names[-1] == "send_response"
```

---

### Step 6: Transition Checklist

**Pre-Transition (From Incubation)**

- [ ] Working prototype
- [ ] Minimum 10 documented edge cases
- [ ] Working system prompt
- [ ] MCP tools defined and tested
- [ ] Channel response patterns identified
- [ ] Escalation rules finalized
- [ ] Performance baseline measured

**Transition Steps**

- [ ] Production folder created
- [ ] Prompts extracted to prompts.py
- [ ] MCP tools → @function_tool
- [ ] Pydantic validation added
- [ ] Error handling added
- [ ] Transition tests created
- [ ] All tests passing

**Ready for Production Build**

- [ ] Database schema designed
- [ ] Kafka topics defined
- [ ] Channel handlers outlined
- [ ] Kubernetes resources estimated
- [ ] API endpoints listed

---

## Part 2: The Specialization Phase (Hours 17–40)

### Objective

## Part 2: The Specialization Phase (Hours 17–40)

### Objective

Transform your incubated prototype into a production-grade Custom Agent that runs 24/7 on Kubernetes with Kafka for event streaming and multi-channel intake.

### Your Role: Builder

You are now engineering for reliability, scale, and governance.

---

### Production Architecture Overview

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ PRODUCTION ARCHITECTURE                                                      │
│                                                                              │
│ CHANNEL INTAKE LAYER                                                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                          │
│  │ Gmail Hook  │  │ Twilio Hook │  │ Web Form    │                          │
│  │ Handler     │  │ Handler     │  │ Handler     │                          │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘                          │
│         │                │                │                                   │
│         └────────────────┼────────────────┘                                   │
│                          ▼                                                   │
│ EVENT STREAMING        ┌──────────┐                                          │
│                        │  Kafka   │                                          │
│                        └────┬─────┘                                          │
│                             ▼                                                │
│ PROCESSING LAYER      ┌───────────┐     ┌──────────┐                         │
│                       │ Agent     │────▶│ Postgres  │                         │
│                       │ Worker    │     │ (State)   │                         │
│                       └─────┬─────┘     └──────────┘                         │
│                             ▼                                                │
│ RESPONSE LAYER   ┌──────────┼──────────┬──────────┐                          │
│                  ▼          ▼          ▼                                           │
│               Gmail API   Twilio API   API/Email                                   │
│                                                                              │
│ INFRASTRUCTURE: Kubernetes (API Pods + Worker Pods + Autoscaling)             │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## Part 3: Integration & Testing (Hours 41–48)

### Exercise 3.1: Multi-Channel E2E Testing (3–4 hours)

Create: `tests/test_multichannel_e2e.py`

```python
import pytest
from httpx import AsyncClient

BASE_URL = "http://localhost:8000"

@pytest.fixture
async def client():
    async with AsyncClient(base_url=BASE_URL) as ac:
        yield ac

class TestWebFormChannel:

    @pytest.mark.asyncio
    async def test_form_submission(self, client):
        response = await client.post("/support/submit", json={
            "name": "Test User",
            "email": "test@example.com",
            "subject": "Help with API",
            "category": "technical",
            "message": "I need help with the API authentication"
        })
        assert response.status_code == 200
        data = response.json()
        assert "ticket_id" in data
```

---

### Exercise 3.2: Load Testing (2–3 hours)

Create: `tests/load_test.py`

```python
from locust import HttpUser, task, between
import random

class WebFormUser(HttpUser):
    wait_time = between(2, 10)
    weight = 3

    @task
    def submit_support_form(self):
        categories = [‘general’, ‘technical’, ‘billing’, ‘feedback’, ‘bug_report’]
        self.client.post("/support/submit", json={
            "name": f"Load Test User {random.randint(1, 10000)}",
            "email": f"loadtest{random.randint(1, 10000)}@example.com",
            "subject": f"Load Test Query {random.randint(1, 100)}",
            "category": random.choice(categories),
            "message": "This is a load test message to verify system performance under stress."
        })

class HealthCheckUser(HttpUser):
    wait_time = between(5, 15)
    weight = 1

    @task
    def check_health(self):
        self.client.get("/health")
```

---

## Deliverables Checklist

### Stage 1: Incubation

- [ ] Working prototype for any channel
- [ ] `specs/discovery-log.md`
- [ ] `specs/customer-success-fte-spec.md`
- [ ] MCP server with 5+ tools
- [ ] Skills manifest
- [ ] Channel response templates
- [ ] 20+ edge cases per channel

### Stage 2: Specialization

- [ ] PostgreSQL schema with multi-channel support
- [ ] OpenAI Agents SDK implementation
- [ ] FastAPI service with channel endpoints
- [ ] Gmail integration (webhook + send)
- [ ] WhatsApp/Twilio integration (webhook + send)
- [ ] Web Support Form (REQUIRED)
- [ ] Kafka topics + processing pipeline
- [ ] Kubernetes deployment manifests
- [ ] Monitoring configuration

### Stage 3: Integration

- [ ] Multi-channel E2E tests passing
- [ ] Load test results documented
- [ ] Deployment + ops documentation
- [ ] Incident response runbook

---

## Scoring Rubric

### Technical Implementation (50 pts)

| Criteria | Points | Requirements |
|----------|--------|--------------|
| Incubation Quality | 10 | Discovery log + multi-channel patterns |
| Agent Implementation | 10 | Tools work + channel-aware responses |
| Web Support Form | 10 | Complete validation + submission + status |
| Channel Integrations | 10 | Gmail + WhatsApp handlers + validation |
| Database & Kafka | 5 | Normalized schema + event streaming |
| Kubernetes Deployment | 5 | Multi-pod scaling + health checks |

### Operational Excellence (25 pts)

| Criteria | Points | Requirements |
|----------|--------|--------------|
| 24/7 Readiness | 10 | Survives restarts, scaling, no SPOF |
| Cross-Channel Continuity | 10 | Unified customer + history preserved |
| Monitoring | 5 | Channel metrics + alerts |

### Business Value (15 pts)

| Criteria | Points | Requirements |
|----------|--------|--------------|
| Customer Experience | 10 | Tone, escalation, sentiment handling |
| Documentation | 5 | Deployment guide, API docs, form guide |

### Innovation (10 pts)

| Criteria | Points | Requirements |
|----------|--------|--------------|
| Creative Solutions | 5 | Novel UX or architecture improvements |
| Evolution Demonstration | 5 | Clear incubation → specialization progression |

---

## Resources

### Required Reading

- Agent Maturity Model (Core framework)
- OpenAI Agents SDK Documentation
- Model Context Protocol Specification
- Gmail API Documentation
- Twilio WhatsApp API Documentation

### Recommended Tools

- **Development:** Claude Code, VS Code, Docker Desktop
- **Database/CRM:** PostgreSQL 16 + pgvector (this IS your CRM)
- **Streaming:** Apache Kafka (Confluent Cloud recommended)
- **Kubernetes:** minikube (local) or cloud provider
- **Email:** Gmail API + Pub/Sub
- **WhatsApp:** Twilio WhatsApp Sandbox

### What You Don’t Need

- ❌ External CRM (Salesforce/HubSpot) — Postgres is your CRM
- ❌ Full website — only the support form
- ❌ Production WhatsApp Business account — Twilio Sandbox is enough

---

## FAQ

**Q: Do I need to integrate with Salesforce, HubSpot, or another CRM?**
A: No. Your PostgreSQL database schema IS your CRM system.

**Q: Do I need real Gmail and WhatsApp accounts?**
A: For development, use Gmail API sandbox and Twilio WhatsApp Sandbox.

**Q: Is the entire website required?**
A: No. Only the Web Support Form component is required.

**Q: How do I test WhatsApp without Twilio costs?**
A: Use the free Twilio WhatsApp Sandbox.

**Q: Can I skip a channel?**
A: Web Form is required. Gmail/WhatsApp are expected but partial is acceptable with limitations documented.

---

## Final Challenge: The 24-Hour Multi-Channel Test

After deployment, your FTE must survive a 24-hour continuous operation test:

1. **Web Form Traffic:** 100+ submissions over 24 hours
2. **Email Simulation:** 50+ Gmail messages processed
3. **WhatsApp Simulation:** 50+ WhatsApp messages processed
4. **Cross-Channel:** 10+ customers contact via multiple channels
5. **Chaos Testing:** Random pod kills every 2 hours

### Metrics Validation

- Uptime > 99.9%
- P95 latency < 3 seconds (all channels)
- Escalation rate < 25%
- Cross-channel customer identification > 95%
- No message loss

✅ **Teams that pass the test have built a true omnichannel Digital FTE.**

**Welcome to the future of customer support. Now build it.**