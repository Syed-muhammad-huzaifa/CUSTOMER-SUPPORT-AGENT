# Quickstart Guide: Customer Success FTE

**Feature**: Customer Success FTE
**Date**: 2026-03-02
**Purpose**: Get the Customer Success AI agent running locally and deploy to production

---

## Prerequisites

### Required Software
- **Docker Desktop** 4.25+ (with Kubernetes enabled for local testing)
- **Python** 3.11+
- **uv** package manager (install: `curl -LsSf https://astral.sh/uv/install.sh | sh`)
- **kubectl** 1.28+ (Kubernetes CLI)
- **PostgreSQL** 16+ (or use Docker)
- **Apache Kafka** 3.6+ (or use Docker)

### Required API Keys
- **Groq API Key** (free tier available at https://console.groq.com) - for LLM agent
- **Gmail API Credentials** (service account JSON)
- **Twilio Account** (Account SID + Auth Token)

**Note**: Embeddings run locally using BGE-small-en-v1.5 (no API key needed)

### System Requirements
- **RAM**: 8GB minimum (16GB recommended)
- **CPU**: 4 cores minimum
- **Disk**: 20GB free space

---

## Quick Start (5 minutes)

### 1. Clone and Setup

```bash
# Navigate to project root
cd /path/to/hackathon-5

# Install dependencies with uv
cd production
uv sync

# Copy environment template
cp .env.example .env

# Edit .env with your API keys
nano .env
```

### 2. Start Local Services

```bash
# Start PostgreSQL, Kafka, and supporting services
docker-compose up -d

# Wait for services to be ready (30 seconds)
docker-compose ps
```

### 3. Initialize Database

```bash
# Run migrations
uv run python scripts/init_database.py

# Seed knowledge base
uv run python scripts/seed_knowledge_base.py --source ../context/product-docs.md
```

### 4. Start the Application

```bash
# Terminal 1: Start API server
uv run uvicorn api.main:app --reload --port 8000

# Terminal 2: Start agent worker
uv run python workers/message_processor.py

# Terminal 3: Start metrics collector
uv run python workers/metrics_collector.py
```

### 5. Test the System

```bash
# Submit a test web form
curl -X POST http://localhost:8000/support/submit \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test User",
    "email": "test@example.com",
    "subject": "Test Question",
    "category": "technical",
    "message": "How do I create a task in FlowForge?"
  }'

# Check ticket status (use ticket_id UUID from response)
curl http://localhost:8000/support/status/550e8400-e29b-41d4-a716-446655440000
```

---

## Detailed Setup

### Environment Variables

Create `.env` file in `production/` directory:

```bash
# LLM Configuration (LiteLLM)
# Supports multiple providers: groq/llama-3.1-70b-versatile, anthropic/claude-3-5-sonnet, ollama/llama3.1, etc.
LLM_MODEL=groq/llama-3.1-70b-versatile
GROQ_API_KEY=gsk_...  # Get free API key from https://console.groq.com
# Optional: Add other provider keys as needed
# ANTHROPIC_API_KEY=sk-ant-...
# OPENAI_API_KEY=sk-...

# Embedding Configuration (Local - BGE-small-en-v1.5)
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
EMBEDDING_DIMENSIONS=384

# Database Configuration
DATABASE_URL=postgresql://app_user:password@localhost:5432/customer_success
DB_POOL_MIN_SIZE=10
DB_POOL_MAX_SIZE=50

# Kafka Configuration
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_CONSUMER_GROUP=agent-workers

# Gmail Configuration
GMAIL_SERVICE_ACCOUNT_FILE=./secrets/gmail-service-account.json
GMAIL_USER_EMAIL=support@flowforge.app
GMAIL_PUBSUB_TOPIC=projects/PROJECT_ID/topics/gmail-notifications

# Twilio Configuration
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886

# Application Configuration
LOG_LEVEL=INFO
ENVIRONMENT=development
API_PORT=8000
WORKER_CONCURRENCY=5

# Feature Flags
ENABLE_SENTIMENT_ANALYSIS=true
ENABLE_CROSS_CHANNEL_LINKING=true
MAX_KB_SEARCHES=2
KB_RELEVANCE_THRESHOLD=0.8
```

### Docker Compose Services

The `docker-compose.yml` provides:

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    ports:
      - "5432:5432"
    environment:
      POSTGRES_DB: customer_success
      POSTGRES_USER: app_user
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data

  kafka:
    image: confluentinc/cp-kafka:7.5.0
    ports:
      - "9092:9092"
    environment:
      KAFKA_BROKER_ID: 1
      KAFKA_ZOOKEEPER_CONNECT: zookeeper:2181
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://localhost:9092

  zookeeper:
    image: confluentinc/cp-zookeeper:7.5.0
    ports:
      - "2181:2181"
    environment:
      ZOOKEEPER_CLIENT_PORT: 2181

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    command: redis-server --appendonly yes

volumes:
  postgres_data:
  kafka_data:
  zookeeper_data:
```

### Database Initialization

```bash
# Create database and extensions
uv run python scripts/init_database.py

# This script:
# 1. Creates database if not exists
# 2. Installs pgvector extension
# 3. Runs all migrations in order
# 4. Creates indexes
# 5. Sets up triggers and functions
```

**Manual initialization** (if script fails):

```bash
# Connect to PostgreSQL
psql -U app_user -d customer_success

# Run migrations manually
\i database/migrations/001_initial_schema.sql
\i database/migrations/002_add_indexes.sql
\i database/migrations/003_add_pgvector.sql
\i database/migrations/004_add_triggers.sql
\i database/migrations/005_add_views.sql
```

### Knowledge Base Seeding

```bash
# Seed from product documentation
uv run python scripts/seed_knowledge_base.py \
  --source ../context/product-docs.md \
  --category features

# Generate embeddings (this may take 2-3 minutes)
# Progress will be shown: [===>    ] 45/100 documents
```

**Verify seeding**:

```bash
psql -U app_user -d customer_success -c \
  "SELECT COUNT(*) FROM knowledge_base;"
```

---

## Running Tests

### Unit Tests

```bash
# Run all unit tests
uv run pytest tests/unit/ -v

# Run specific test file
uv run pytest tests/unit/test_agent.py -v

# Run with coverage
uv run pytest tests/unit/ --cov=production --cov-report=html
```

### Integration Tests

```bash
# Ensure services are running
docker-compose up -d

# Run integration tests
uv run pytest tests/integration/ -v

# Test specific channel
uv run pytest tests/integration/test_channels.py::test_gmail_webhook -v
```

### End-to-End Tests

```bash
# Run full E2E test suite
uv run pytest tests/test_e2e.py -v

# This tests:
# - Web form submission → agent processing → response
# - Email webhook → agent processing → email reply
# - WhatsApp webhook → agent processing → WhatsApp reply
# - Cross-channel conversation continuity
```

### Load Testing

```bash
# Install locust
uv pip install locust

# Run load test
uv run locust -f tests/load_test.py --host=http://localhost:8000

# Open browser: http://localhost:8089
# Configure: 100 users, 10 spawn rate
# Run for 5 minutes
```

---

## Kubernetes Deployment

### Local Kubernetes (minikube)

```bash
# Start minikube
minikube start --cpus=4 --memory=8192

# Enable ingress
minikube addons enable ingress

# Build Docker image
docker build -t customer-success-fte:latest .

# Load image into minikube
minikube image load customer-success-fte:latest

# Apply Kubernetes manifests
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets.yaml
kubectl apply -f k8s/postgres-statefulset.yaml
kubectl apply -f k8s/kafka-deployment.yaml
kubectl apply -f k8s/api-deployment.yaml
kubectl apply -f k8s/worker-deployment.yaml
kubectl apply -f k8s/api-service.yaml
kubectl apply -f k8s/ingress.yaml

# Wait for pods to be ready
kubectl get pods -n customer-success -w

# Check logs
kubectl logs -n customer-success -l app=api --tail=50
kubectl logs -n customer-success -l app=worker --tail=50
```

### Production Kubernetes (Cloud)

```bash
# Set kubectl context to production cluster
kubectl config use-context production

# Create namespace
kubectl create namespace customer-success

# Create secrets (from .env file)
kubectl create secret generic app-secrets \
  --from-env-file=.env \
  -n customer-success

# Apply manifests
kubectl apply -f k8s/ -n customer-success

# Verify deployment
kubectl get all -n customer-success

# Check health
kubectl get pods -n customer-success
kubectl describe pod <pod-name> -n customer-success
```

### Scaling

```bash
# Scale API pods
kubectl scale deployment api --replicas=5 -n customer-success

# Scale worker pods
kubectl scale deployment worker --replicas=10 -n customer-success

# Enable autoscaling
kubectl apply -f k8s/hpa.yaml -n customer-success

# Check autoscaler status
kubectl get hpa -n customer-success
```

---

## Monitoring & Debugging

### Health Checks

```bash
# Liveness probe
curl http://localhost:8000/health

# Readiness probe
curl http://localhost:8000/health/ready

# Expected response:
# {
#   "status": "ready",
#   "checks": {
#     "database": "ok",
#     "kafka": "ok"
#   }
# }
```

### Logs

```bash
# API logs
kubectl logs -n customer-success -l app=api --tail=100 -f

# Worker logs
kubectl logs -n customer-success -l app=worker --tail=100 -f

# Filter by level
kubectl logs -n customer-success -l app=api | grep ERROR

# Export logs
kubectl logs -n customer-success -l app=api --since=1h > api-logs.txt
```

### Kafka Monitoring

```bash
# List topics
docker exec -it kafka kafka-topics --list --bootstrap-server localhost:9092

# Check consumer group lag
docker exec -it kafka kafka-consumer-groups \
  --bootstrap-server localhost:9092 \
  --group agent-workers \
  --describe

# View messages (for debugging)
docker exec -it kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic customer-messages-inbound \
  --from-beginning \
  --max-messages 10
```

### Database Queries

```bash
# Connect to database
kubectl exec -it postgres-0 -n customer-success -- psql -U app_user -d customer_success

# Check recent tickets
SELECT ticket_id, status, channel, created_at
FROM tickets
ORDER BY created_at DESC
LIMIT 10;

# Check escalation rate
SELECT
  COUNT(*) FILTER (WHERE escalation_id IS NOT NULL) * 100.0 / COUNT(*) as escalation_rate
FROM tickets
WHERE created_at > NOW() - INTERVAL '24 hours';

# Check sentiment distribution
SELECT
  CASE
    WHEN sentiment_score < 0.3 THEN 'negative'
    WHEN sentiment_score < 0.7 THEN 'neutral'
    ELSE 'positive'
  END as sentiment,
  COUNT(*)
FROM conversations
GROUP BY 1;
```

### Metrics Dashboard

```bash
# Port-forward Prometheus (if installed)
kubectl port-forward -n monitoring svc/prometheus 9090:9090

# Open browser: http://localhost:9090

# Example queries:
# - Rate of incoming messages: rate(kafka_messages_total[5m])
# - Agent processing time: histogram_quantile(0.95, agent_processing_seconds)
# - Escalation rate: escalations_total / tickets_total
```

---

## Common Issues & Solutions

### Issue: Database connection failed

**Symptoms**: `connection refused` or `timeout` errors

**Solution**:
```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# Check connection
psql -U app_user -h localhost -d customer_success

# Restart PostgreSQL
docker-compose restart postgres
```

### Issue: Kafka consumer lag increasing

**Symptoms**: Messages not being processed, lag > 1000

**Solution**:
```bash
# Check worker pods
kubectl get pods -n customer-success -l app=worker

# Scale up workers
kubectl scale deployment worker --replicas=10 -n customer-success

# Check for errors in worker logs
kubectl logs -n customer-success -l app=worker | grep ERROR
```

### Issue: Knowledge base search returns no results

**Symptoms**: All queries escalate with `no_information_found`

**Solution**:
```bash
# Check if knowledge base is seeded
psql -U app_user -d customer_success -c "SELECT COUNT(*) FROM knowledge_base;"

# Re-seed if empty
uv run python scripts/seed_knowledge_base.py --source ../context/product-docs.md

# Check pgvector index
psql -U app_user -d customer_success -c "\d knowledge_base"
```

### Issue: Gmail webhook not receiving messages

**Symptoms**: No messages from email channel

**Solution**:
```bash
# Verify Gmail watch is active
uv run python scripts/check_gmail_watch.py

# Renew watch (expires after 7 days)
uv run python scripts/renew_gmail_watch.py

# Check Pub/Sub subscription
gcloud pubsub subscriptions list
```

### Issue: High memory usage in worker pods

**Symptoms**: Pods being OOMKilled

**Solution**:
```bash
# Check memory usage
kubectl top pods -n customer-success

# Increase memory limits in k8s/worker-deployment.yaml
resources:
  limits:
    memory: "2Gi"  # Increase from 1Gi

# Apply changes
kubectl apply -f k8s/worker-deployment.yaml -n customer-success
```

---

## Development Workflow

### Making Changes

```bash
# 1. Create feature branch
git checkout -b feature/improve-sentiment-analysis

# 2. Make changes to code
nano agent/tools.py

# 3. Run tests
uv run pytest tests/unit/test_tools.py -v

# 4. Test locally
docker-compose restart worker

# 5. Commit and push
git add .
git commit -m "Improve sentiment analysis accuracy"
git push origin feature/improve-sentiment-analysis
```

### Hot Reload (Development)

```bash
# API server with auto-reload
uv run uvicorn api.main:app --reload --port 8000

# Worker with auto-reload (using watchdog)
uv run watchmedo auto-restart \
  --directory=./workers \
  --pattern="*.py" \
  --recursive \
  -- python workers/message_processor.py
```

### Debugging

```python
# Add breakpoint in code
import pdb; pdb.set_trace()

# Or use ipdb for better experience
import ipdb; ipdb.set_trace()

# Run with debugger
uv run python -m pdb workers/message_processor.py
```

---

## Performance Tuning

### Database Optimization

```sql
-- Analyze query performance
EXPLAIN ANALYZE
SELECT * FROM tickets WHERE customer_id = '...';

-- Update statistics
ANALYZE tickets;

-- Reindex if needed
REINDEX TABLE knowledge_base;
```

### Kafka Optimization

```python
# Increase batch size for higher throughput
producer_config = {
    'batch_size': 32768,  # 32KB
    'linger_ms': 20,      # Wait 20ms to batch
}

# Increase consumer fetch size
consumer_config = {
    'max_poll_records': 50,  # Process 50 messages per poll
    'fetch_min_bytes': 10240,  # 10KB minimum fetch
}
```

### Agent Optimization

```python
# Cache frequent KB queries
from functools import lru_cache

@lru_cache(maxsize=1000)
def search_knowledge_base_cached(query: str):
    return search_knowledge_base(query)
```

---

## 24-Hour Validation Test

### Running the Test

```bash
# Start all services
docker-compose up -d
kubectl apply -f k8s/ -n customer-success

# Run 24-hour test script
uv run python tests/24hour_test.py \
  --duration=24 \
  --web-form-rate=100 \
  --email-rate=50 \
  --whatsapp-rate=50 \
  --chaos-interval=2h

# Monitor progress
tail -f tests/24hour_test.log
```

### Success Criteria

- ✅ Uptime > 99.9% (< 1.44 minutes downtime)
- ✅ P95 latency < 3 seconds
- ✅ Escalation rate < 25%
- ✅ Cross-channel ID accuracy > 95%
- ✅ No message loss during pod restarts
- ✅ All health checks passing

### Validation Report

```bash
# Generate report after test completes
uv run python tests/generate_report.py \
  --log-file tests/24hour_test.log \
  --output tests/validation_report.html

# Open report
open tests/validation_report.html
```

---

## Next Steps

After completing quickstart:

1. **Review Logs**: Check for any errors or warnings
2. **Run Load Tests**: Validate performance under load
3. **Configure Monitoring**: Set up Prometheus + Grafana
4. **Set Up Alerts**: Configure alerting for critical metrics
5. **Document Runbooks**: Create incident response procedures
6. **Schedule Backups**: Set up automated database backups
7. **Plan Capacity**: Estimate resource needs for production load

---

## Additional Resources

- **API Documentation**: http://localhost:8000/docs (Swagger UI)
- **Spec**: `specs/001-customer-success-fte/spec.md`
- **Plan**: `specs/001-customer-success-fte/plan.md`
- **Data Model**: `specs/001-customer-success-fte/data-model.md`
- **Transition Checklist**: `specs/001-customer-success-fte/transition-checklist.md`

---

**Quickstart Status**: ✅ COMPLETE
**Ready for**: Implementation (`/sp.tasks` command)
