# Research & Technical Decisions: Customer Success FTE

**Feature**: Customer Success FTE
**Date**: 2026-03-02
**Purpose**: Document research findings and technical decisions for production implementation

---

## R1: LiteLLM + OpenAI Agents SDK Production Patterns

### Question
How to structure production agents with OpenAI Agents SDK using LiteLLM for multi-provider support?

### Decision
Use OpenAI Agents SDK with LiteLLM as the agentic layer, enabling async/await patterns, structured tool definitions via `@function_tool`, and Pydantic validation for all inputs/outputs. LiteLLM provides unified interface to 100+ LLM providers (Groq, Anthropic, local models, etc.).

### Rationale
- **Multi-Provider Support**: LiteLLM provides unified interface to 100+ LLM providers (Groq, Anthropic, Ollama, etc.)
- **Cost Optimization**: Easy switching between providers based on cost/performance
- **No Vendor Lock-in**: Can use free/open-source models (Llama, Mistral, etc.)
- **Type Safety**: Pydantic models catch validation errors before agent execution
- **Async Support**: Native async/await enables high concurrency without blocking
- **Tool Composition**: `@function_tool` decorator provides clean separation of concerns
- **Error Handling**: SDK provides built-in retry logic and error propagation
- **Observability**: Tool execution traces available for debugging

### Implementation Pattern

```python
from agents import Agent, function_tool
from pydantic import BaseModel, Field
from typing import Optional
import litellm

# Configure LiteLLM for multi-provider support
litellm.set_verbose = True  # Enable logging

class SearchInput(BaseModel):
    query: str = Field(description="Search query")
    max_results: int = Field(default=5, ge=1, le=10)

@function_tool
async def search_knowledge_base(input: SearchInput) -> str:
    """Search product documentation for relevant information."""
    try:
        # Implementation with error handling
        results = await kb_search(input.query, input.max_results)
        return format_results(results)
    except Exception as e:
        logger.error(f"KB search failed: {e}")
        return "Knowledge base temporarily unavailable."

# Agent initialization with LiteLLM
agent = Agent(
    name="customer-success-agent",
    instructions=SYSTEM_PROMPT,
    tools=[search_knowledge_base, create_ticket, escalate_to_human],
    model="groq/llama-3.1-70b-versatile",  # LiteLLM provider/model format
    # Can easily switch to: "anthropic/claude-3-5-sonnet", "ollama/llama3.1", etc.
)
```

### Context Management
- Use agent.run() with context dict for channel, customer_id
- Store conversation state in PostgreSQL, not agent memory
- Pass relevant history as context, not full conversation

### Error Handling Strategy
- Tool-level: Try/catch with fallback responses
- Agent-level: Retry with exponential backoff (max 3 attempts)
- System-level: Dead letter queue for unrecoverable failures

### Alternatives Considered
- LangChain: Rejected due to heavier abstractions, less control
- Custom agent loop: Rejected due to reinventing SDK capabilities

---

## R2: Kafka Event Streaming for Customer Support

### Question
What Kafka topic design and consumer patterns work best for multi-channel customer support?

### Decision
Use 4 topics with customer_id partitioning for ordering, consumer groups for worker scaling, and at-least-once delivery semantics.

### Topic Design

**customer-messages-inbound** (10 partitions)
- Partition key: `customer_id` (ensures message ordering per customer)
- Replication factor: 3 (fault tolerance)
- Retention: 7 days (compliance, replay capability)
- Producers: Gmail webhook, Twilio webhook, Web form API

**agent-responses-outbound** (10 partitions)
- Partition key: `customer_id`
- Replication factor: 3
- Retention: 7 days
- Consumers: Channel senders (Gmail, Twilio, Web form)

**escalations** (5 partitions)
- Partition key: `ticket_id`
- Replication factor: 3
- Retention: 30 days (audit trail)
- Consumers: Human agent dashboard, alerting system

**metrics** (3 partitions)
- Partition key: `metric_type`
- Replication factor: 3
- Retention: 90 days
- Consumers: Metrics aggregator, monitoring system

### Consumer Pattern

```python
from aiokafka import AIOKafkaConsumer
import asyncio

async def process_messages():
    consumer = AIOKafkaConsumer(
        'customer-messages-inbound',
        bootstrap_servers='kafka:9092',
        group_id='agent-workers',
        enable_auto_commit=False,  # Manual commit after processing
        auto_offset_reset='earliest'
    )

    await consumer.start()
    try:
        async for msg in consumer:
            try:
                # Process message
                result = await agent.run(parse_message(msg.value))

                # Publish response
                await producer.send('agent-responses-outbound', result)

                # Commit offset only after successful processing
                await consumer.commit()
            except Exception as e:
                logger.error(f"Processing failed: {e}")
                # Don't commit - message will be retried
                await send_to_dlq(msg)
    finally:
        await consumer.stop()
```

### Ordering Guarantees
- Partition by customer_id ensures messages from same customer processed in order
- Single consumer per partition prevents race conditions
- Commit offset only after successful processing

### Scalability
- Consumer group with N workers processes N partitions in parallel
- Add workers to scale horizontally (up to partition count)
- Rebalancing handled automatically by Kafka

### Delivery Semantics
- **At-least-once**: Preferred for customer messages (no loss acceptable)
- Idempotent processing: Check ticket_id before creating duplicate tickets
- Dead letter queue: After 3 failed attempts, route to DLQ for manual review

### Alternatives Considered
- Redis Streams: Rejected due to less mature clustering, weaker durability
- RabbitMQ: Rejected due to lower throughput, more complex operations
- Direct API calls: Rejected due to tight coupling, no retry mechanism

---

## R3: PostgreSQL + pgvector for Semantic Search

### Question
How to optimize pgvector for knowledge base search with <500ms latency?

### Decision
Use HNSW index with BGE-small-en-v1.5 embeddings (384 dimensions), connection pooling with asyncpg, and relevance threshold filtering.

### Index Configuration

```sql
-- Create vector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Knowledge base table
CREATE TABLE knowledge_base (
    entry_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT,
    keywords TEXT[],
    embedding vector(384),  -- BGE-small-en-v1.5 (BAAI)
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- HNSW index for fast approximate nearest neighbor search
CREATE INDEX idx_kb_embedding ON knowledge_base
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Additional indexes
CREATE INDEX idx_kb_category ON knowledge_base(category);
CREATE INDEX idx_kb_keywords ON knowledge_base USING GIN(keywords);
```

### Query Pattern

```python
import asyncpg
from sentence_transformers import SentenceTransformer

# Initialize embedding model (load once at startup)
embedding_model = SentenceTransformer('BAAI/bge-small-en-v1.5')

async def search_knowledge_base(query: str, threshold: float = 0.8, max_results: int = 5):
    # Generate embedding locally (384 dimensions)
    embedding = embedding_model.encode(query, normalize_embeddings=True).tolist()

    # Query with similarity threshold
    async with db_pool.acquire() as conn:
        results = await conn.fetch("""
            SELECT
                title,
                content,
                category,
                1 - (embedding <=> $1::vector) as similarity
            FROM knowledge_base
            WHERE 1 - (embedding <=> $1::vector) > $2
            ORDER BY embedding <=> $1::vector
            LIMIT $3
        """, embedding, threshold, max_results)

    return results
```

### Performance Optimization

**Connection Pooling**:
```python
db_pool = await asyncpg.create_pool(
    host='postgres',
    database='customer_success',
    user='app_user',
    password='***',
    min_size=10,
    max_size=50,
    command_timeout=5.0
)
```

**Index Parameters**:
- `m=16`: Number of connections per layer (balance speed/accuracy)
- `ef_construction=64`: Build-time search depth (higher = better recall)
- `ef_search=40`: Query-time search depth (set at query time)

**Caching Strategy** (optional):
- Cache frequent queries in Redis with 1-hour TTL
- Cache key: hash(query_text)
- Reduces embedding API calls and DB load

### Benchmark Results (Expected)
- Index build time: ~5 minutes for 10,000 documents
- Query latency: 50-200ms (p95 < 300ms)
- Recall@5: >95% compared to exact search
- Throughput: 100+ queries/second with connection pool

### Alternatives Considered
- Pinecone: Rejected due to $70/month cost, vendor lock-in
- Weaviate: Rejected due to operational complexity, separate service
- Elasticsearch: Rejected due to higher resource usage, less accurate semantic search

---

## R4: Gmail API + Pub/Sub Integration

### Question
How to reliably receive and send Gmail messages at scale?

### Decision
Use Gmail API watch() with Cloud Pub/Sub for push notifications, webhook verification, and exponential backoff for rate limits.

### Receiving Messages (Push Notifications)

```python
from google.oauth2 import service_account
from googleapiclient.discovery import build
from fastapi import Request, HTTPException
import base64
import json

# Setup Gmail API
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']
credentials = service_account.Credentials.from_service_account_file(
    'service-account.json', scopes=SCOPES
)
gmail_service = build('gmail', 'v1', credentials=credentials)

# Watch mailbox (renew every 7 days)
async def setup_gmail_watch():
    request = {
        'labelIds': ['INBOX'],
        'topicName': 'projects/PROJECT_ID/topics/gmail-notifications'
    }
    response = gmail_service.users().watch(userId='me', body=request).execute()
    return response

# Webhook handler
@app.post("/webhooks/gmail")
async def gmail_webhook(request: Request):
    # Verify Pub/Sub signature
    body = await request.body()
    message = json.loads(body)

    # Decode Pub/Sub message
    data = base64.b64decode(message['message']['data'])
    notification = json.loads(data)

    # Fetch full message
    msg_id = notification['historyId']
    message = gmail_service.users().messages().get(
        userId='me',
        id=msg_id,
        format='full'
    ).execute()

    # Parse and publish to Kafka
    parsed = parse_gmail_message(message)
    await kafka_producer.send('customer-messages-inbound', parsed)

    return {"status": "ok"}
```

### Sending Messages

```python
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import base64

async def send_gmail_response(to_email: str, subject: str, body: str):
    message = MIMEMultipart('alternative')
    message['To'] = to_email
    message['From'] = 'support@flowforge.app'
    message['Subject'] = f"Re: {subject}"

    # HTML version
    html_part = MIMEText(body, 'html')
    message.attach(html_part)

    # Encode and send
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

    try:
        sent_message = gmail_service.users().messages().send(
            userId='me',
            body={'raw': raw}
        ).execute()
        return sent_message['id']
    except Exception as e:
        if 'quotaExceeded' in str(e):
            # Exponential backoff
            await asyncio.sleep(2 ** retry_count)
            return await send_gmail_response(to_email, subject, body)
        raise
```

### Rate Limiting
- Gmail API quota: 1 billion quota units/day
- Send message: 100 units (10M emails/day theoretical)
- Get message: 5 units
- Watch: 10 units
- **Mitigation**: Exponential backoff, queue in Kafka when rate limited

### Webhook Security
- Verify Pub/Sub JWT token
- Check message signature
- Validate sender domain

### Alternatives Considered
- IMAP polling: Rejected due to higher latency, more complex state management
- SendGrid for sending: Rejected to keep single Gmail integration

---

## R5: Twilio WhatsApp Business API

### Question
How to handle WhatsApp message bursts and maintain conversation context?

### Decision
Use Twilio WhatsApp API with webhook signature verification, 8-12 second message merging window, and character limit handling.

### Receiving Messages

```python
from twilio.request_validator import RequestValidator
from fastapi import Request, HTTPException
import asyncio

validator = RequestValidator(TWILIO_AUTH_TOKEN)

@app.post("/webhooks/twilio")
async def twilio_webhook(request: Request):
    # Verify Twilio signature
    signature = request.headers.get('X-Twilio-Signature')
    url = str(request.url)
    params = await request.form()

    if not validator.validate(url, params, signature):
        raise HTTPException(status_code=403, detail="Invalid signature")

    # Parse WhatsApp message
    from_number = params.get('From')  # whatsapp:+14155551234
    body = params.get('Body')
    message_sid = params.get('MessageSid')

    # Check for burst messages (merge within 8-12 seconds)
    customer_phone = from_number.replace('whatsapp:', '')
    await handle_whatsapp_burst(customer_phone, body, message_sid)

    return {"status": "ok"}

# Burst message handling
burst_buffer = {}  # {customer_phone: {'messages': [], 'timer': Task}}

async def handle_whatsapp_burst(phone: str, message: str, msg_id: str):
    if phone not in burst_buffer:
        burst_buffer[phone] = {'messages': [], 'timer': None}

    burst_buffer[phone]['messages'].append(message)

    # Cancel existing timer
    if burst_buffer[phone]['timer']:
        burst_buffer[phone]['timer'].cancel()

    # Set new timer (10 seconds)
    async def process_burst():
        await asyncio.sleep(10)
        merged = ' '.join(burst_buffer[phone]['messages'])
        await kafka_producer.send('customer-messages-inbound', {
            'channel': 'whatsapp',
            'customer_phone': phone,
            'content': merged
        })
        del burst_buffer[phone]

    burst_buffer[phone]['timer'] = asyncio.create_task(process_burst())
```

### Sending Messages

```python
from twilio.rest import Client

twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

async def send_whatsapp_response(to_phone: str, message: str):
    # Split if exceeds 300 characters
    if len(message) <= 300:
        messages = [message]
    else:
        # Split at sentence boundaries
        messages = split_message(message, max_length=280)

    for i, msg in enumerate(messages):
        if len(messages) > 1:
            msg = f"{msg} ({i+1}/{len(messages)})"

        twilio_client.messages.create(
            from_='whatsapp:+14155238886',  # Twilio sandbox number
            to=f'whatsapp:{to_phone}',
            body=msg
        )

        # Rate limit: 1 message/second
        if i < len(messages) - 1:
            await asyncio.sleep(1)
```

### Message Splitting Strategy
```python
def split_message(text: str, max_length: int = 280) -> list[str]:
    """Split long message at sentence boundaries."""
    sentences = text.split('. ')
    chunks = []
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) + 2 <= max_length:
            current += sentence + ". "
        else:
            if current:
                chunks.append(current.strip())
            current = sentence + ". "

    if current:
        chunks.append(current.strip())

    return chunks
```

### Rate Limits
- Twilio WhatsApp: 80 messages/second (sandbox: 1/second)
- **Mitigation**: Queue messages, send with 1-second delay

### Alternatives Considered
- WhatsApp Business API (direct): Rejected due to complex approval process
- SMS fallback: Rejected to keep focused on WhatsApp

---

## R6: Kubernetes Deployment for 99.9% Uptime

### Question
What K8s patterns ensure no message loss during pod restarts?

### Decision
Use StatefulSets for Kafka/PostgreSQL, Deployments with PodDisruptionBudgets for stateless services, graceful shutdown handlers, and health probes.

### Deployment Architecture

```yaml
# API Deployment (stateless)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 1
      maxSurge: 1
  template:
    spec:
      containers:
      - name: api
        image: customer-success-api:latest
        ports:
        - containerPort: 8000
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health/ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        lifecycle:
          preStop:
            exec:
              command: ["/bin/sh", "-c", "sleep 15"]  # Graceful shutdown
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"

---
# Worker Deployment (stateless)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: worker
spec:
  replicas: 5
  template:
    spec:
      containers:
      - name: worker
        image: customer-success-worker:latest
        env:
        - name: KAFKA_GROUP_ID
          value: "agent-workers"
        lifecycle:
          preStop:
            exec:
              command: ["/bin/sh", "-c", "kill -SIGTERM 1 && sleep 30"]
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"

---
# PodDisruptionBudget
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: api-pdb
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: api

---
# Horizontal Pod Autoscaler
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: worker-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: worker
  minReplicas: 5
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### Graceful Shutdown Pattern

```python
import signal
import asyncio

class GracefulShutdown:
    def __init__(self):
        self.shutdown_event = asyncio.Event()
        signal.signal(signal.SIGTERM, self.handle_sigterm)

    def handle_sigterm(self, signum, frame):
        print("Received SIGTERM, initiating graceful shutdown...")
        self.shutdown_event.set()

    async def wait_for_shutdown(self):
        await self.shutdown_event.wait()

# Worker implementation
async def worker_main():
    shutdown = GracefulShutdown()
    consumer = await create_kafka_consumer()

    try:
        while not shutdown.shutdown_event.is_set():
            msg = await consumer.getone(timeout=1.0)
            if msg:
                await process_message(msg)
                await consumer.commit()
    finally:
        print("Completing in-flight messages...")
        await consumer.stop()
        print("Shutdown complete")
```

### Health Checks

```python
from fastapi import FastAPI, Response

app = FastAPI()

@app.get("/health")
async def liveness():
    """Liveness probe - is process alive?"""
    return {"status": "ok"}

@app.get("/health/ready")
async def readiness():
    """Readiness probe - can accept traffic?"""
    try:
        # Check DB connection
        async with db_pool.acquire() as conn:
            await conn.fetchval("SELECT 1")

        # Check Kafka connection
        await kafka_producer.send_and_wait(
            'health-check',
            b'ping',
            timeout=2.0
        )

        return {"status": "ready"}
    except Exception as e:
        return Response(
            content=f"Not ready: {e}",
            status_code=503
        )
```

### Chaos Testing Strategy
- Random pod kills every 2 hours
- Network partition simulation
- Database connection failures
- Kafka broker restarts

### Alternatives Considered
- Serverless (Lambda): Rejected due to cold start latency, state management complexity
- VM-based: Rejected due to slower scaling, higher operational overhead

---

## R7: Cross-Channel Identity Resolution

### Question
How to safely link customer identities across email, phone, and web form?

### Decision
Use confidence-scored matching with high-confidence auto-linking (≥0.9), medium-confidence verification prompts (0.7-0.89), and low-confidence separate treatment (<0.7).

### Matching Algorithm

```python
from dataclasses import dataclass
from typing import Optional
import re

@dataclass
class IdentityMatch:
    customer_id: str
    confidence: float
    match_reason: str

async def identify_customer(
    email: Optional[str] = None,
    phone: Optional[str] = None,
    name: Optional[str] = None
) -> IdentityMatch:
    """
    Identify customer with confidence scoring.

    Confidence levels:
    - ≥0.9: High confidence (auto-link)
    - 0.7-0.89: Medium confidence (verify)
    - <0.7: Low confidence (separate customer)
    """

    # Normalize inputs
    if email:
        email = email.lower().strip()
    if phone:
        phone = normalize_phone(phone)  # Convert to E.164

    # Exact email match (highest confidence)
    if email:
        customer = await db.fetchrow(
            "SELECT customer_id FROM customers WHERE email = $1",
            email
        )
        if customer:
            return IdentityMatch(
                customer_id=customer['customer_id'],
                confidence=1.0,
                match_reason="exact_email_match"
            )

    # Exact phone match (high confidence)
    if phone:
        customer = await db.fetchrow(
            "SELECT customer_id FROM customers WHERE phone = $1",
            phone
        )
        if customer:
            return IdentityMatch(
                customer_id=customer['customer_id'],
                confidence=0.95,
                match_reason="exact_phone_match"
            )

    # Fuzzy name matching (medium confidence)
    if name and (email or phone):
        # Use trigram similarity
        customers = await db.fetch("""
            SELECT
                customer_id,
                name,
                similarity(name, $1) as sim
            FROM customers
            WHERE similarity(name, $1) > 0.7
            ORDER BY sim DESC
            LIMIT 5
        """, name)

        if customers:
            best_match = customers[0]

            # Check if same domain (email) or area code (phone)
            domain_match = False
            if email and best_match.get('email'):
                domain_match = email.split('@')[1] == best_match['email'].split('@')[1]

            confidence = best_match['sim']
            if domain_match:
                confidence += 0.1  # Boost for same domain

            if confidence >= 0.7:
                return IdentityMatch(
                    customer_id=best_match['customer_id'],
                    confidence=min(confidence, 0.89),  # Cap at medium
                    match_reason="fuzzy_name_match"
                )

    # No match found - new customer
    return IdentityMatch(
        customer_id=None,
        confidence=0.0,
        match_reason="no_match"
    )

def normalize_phone(phone: str) -> str:
    """Normalize phone to E.164 format."""
    # Remove all non-digits
    digits = re.sub(r'\D', '', phone)

    # Add country code if missing (assume US +1)
    if len(digits) == 10:
        digits = '1' + digits

    return '+' + digits
```

### Linking Strategy

```python
async def link_customer_identifier(
    customer_id: str,
    identifier_type: str,
    identifier_value: str,
    confidence: float
):
    """Link additional identifier to existing customer."""
    await db.execute("""
        INSERT INTO customer_identifiers
        (customer_id, identifier_type, identifier_value, confidence_score, verified)
        VALUES ($1, $2, $3, $4, $5)
        ON CONFLICT (customer_id, identifier_value) DO NOTHING
    """, customer_id, identifier_type, identifier_value, confidence, confidence >= 0.9)
```

### Verification Prompts

```python
async def handle_medium_confidence_match(match: IdentityMatch, channel: str):
    """Prompt customer to verify identity for medium-confidence matches."""
    if match.confidence >= 0.7 and match.confidence < 0.9:
        verification_prompt = (
            "I found a previous conversation that might be yours. "
            "To confirm, could you provide your workspace name or a recent ticket ID?"
        )
        return verification_prompt
    return None
```

### Privacy Considerations
- Never ask for passwords, OTPs, or payment details
- Use non-sensitive verification (workspace name, ticket ID)
- Log all identity linking events for audit
- Support GDPR data deletion (cascade delete identifiers)

### Alternatives Considered
- Aggressive linking (low threshold): Rejected due to privacy risks
- No cross-channel linking: Rejected due to poor UX (repeated questions)
- Blockchain-based identity: Rejected due to unnecessary complexity

---

## Summary of Key Decisions

| Area | Decision | Rationale |
|------|----------|-----------|
| Agent Framework | OpenAI Agents SDK | Type safety, async support, production-ready |
| Event Streaming | Kafka (4 topics) | Decoupling, scalability, reliability |
| Database | PostgreSQL + pgvector | Unified storage, ACID, cost-effective |
| Semantic Search | HNSW index, 0.8 threshold | <500ms latency, 95% recall |
| Gmail Integration | API + Pub/Sub | Push notifications, reliable delivery |
| WhatsApp Integration | Twilio API | Burst handling, character limits |
| Kubernetes | StatefulSets + Deployments | 99.9% uptime, graceful shutdown |
| Identity Resolution | Confidence scoring | Privacy-safe, accurate linking |

---

**Research Status**: ✅ COMPLETE
**Next Phase**: Phase 1 - Design & Contracts (data-model.md, contracts/, quickstart.md)
