-- Migration 002: Add Performance Indexes
-- Covers all foreign keys and common query patterns

-- Customers
CREATE INDEX IF NOT EXISTS idx_customers_email ON customers(email);

-- Customer Identifiers
CREATE INDEX IF NOT EXISTS idx_customer_identifiers_value ON customer_identifiers(identifier_value);
CREATE INDEX IF NOT EXISTS idx_customer_identifiers_customer ON customer_identifiers(customer_id);

-- Conversations
CREATE INDEX IF NOT EXISTS idx_conversations_customer ON conversations(customer_id);
CREATE INDEX IF NOT EXISTS idx_conversations_status ON conversations(status);
CREATE INDEX IF NOT EXISTS idx_conversations_channel ON conversations(initial_channel);
CREATE INDEX IF NOT EXISTS idx_conversations_started ON conversations(started_at DESC);

-- Messages
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_channel ON messages(channel);
CREATE INDEX IF NOT EXISTS idx_messages_created ON messages(created_at DESC);

-- Tickets
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
CREATE INDEX IF NOT EXISTS idx_tickets_channel ON tickets(source_channel);
CREATE INDEX IF NOT EXISTS idx_tickets_customer ON tickets(customer_id);
CREATE INDEX IF NOT EXISTS idx_tickets_created ON tickets(created_at DESC);

-- Knowledge Base
CREATE INDEX IF NOT EXISTS idx_knowledge_category ON knowledge_base(category);

-- Agent Metrics
CREATE INDEX IF NOT EXISTS idx_metrics_name ON agent_metrics(metric_name);
CREATE INDEX IF NOT EXISTS idx_metrics_channel ON agent_metrics(channel);
CREATE INDEX IF NOT EXISTS idx_metrics_recorded ON agent_metrics(recorded_at DESC);
