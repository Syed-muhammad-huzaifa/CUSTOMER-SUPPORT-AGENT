-- Customer Identification Database Schema
-- PostgreSQL 14+
-- Supports customer identity resolution across multiple channels

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable pg_trgm for fuzzy text matching
CREATE EXTENSION IF NOT EXISTS pg_trgm;

---
-- Table: customers
-- Core customer profile with primary identifiers
---

CREATE TABLE customers (
    customer_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    primary_email TEXT,
    primary_phone TEXT,
    name TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_seen TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    total_messages INTEGER DEFAULT 0,
    opt_out_sharing BOOLEAN DEFAULT FALSE,
    metadata JSONB DEFAULT '{}'::jsonb,

    -- Constraints
    CONSTRAINT email_or_phone_required CHECK (
        primary_email IS NOT NULL OR primary_phone IS NOT NULL
    ),
    CONSTRAINT valid_email CHECK (
        primary_email IS NULL OR primary_email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'
    ),
    CONSTRAINT valid_phone CHECK (
        primary_phone IS NULL OR primary_phone ~* '^\+[1-9]\d{1,14}$'
    )
);

-- Indexes for customers table
CREATE INDEX idx_customers_email ON customers(primary_email) WHERE primary_email IS NOT NULL;
CREATE INDEX idx_customers_phone ON customers(primary_phone) WHERE primary_phone IS NOT NULL;
CREATE INDEX idx_customers_name ON customers(name) WHERE name IS NOT NULL;
CREATE INDEX idx_customers_last_seen ON customers(last_seen DESC);
CREATE INDEX idx_customers_created ON customers(created_at DESC);

-- Trigram index for fuzzy name matching
CREATE INDEX idx_customers_name_trgm ON customers USING gin(name gin_trgm_ops) WHERE name IS NOT NULL;

-- Comments
COMMENT ON TABLE customers IS 'Core customer profiles with primary identifiers';
COMMENT ON COLUMN customers.customer_id IS 'Unique customer identifier (UUID)';
COMMENT ON COLUMN customers.primary_email IS 'Primary email address (normalized, lowercase)';
COMMENT ON COLUMN customers.primary_phone IS 'Primary phone number (E.164 format)';
COMMENT ON COLUMN customers.name IS 'Customer full name';
COMMENT ON COLUMN customers.last_seen IS 'Last interaction timestamp';
COMMENT ON COLUMN customers.total_messages IS 'Total message count across all channels';
COMMENT ON COLUMN customers.opt_out_sharing IS 'CCPA opt-out flag';
COMMENT ON COLUMN customers.metadata IS 'Additional customer metadata (JSON)';

---
-- Table: customer_identifiers
-- Additional identifiers linked to customer (cross-channel linking)
---

CREATE TABLE customer_identifiers (
    id SERIAL PRIMARY KEY,
    customer_id UUID NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    identifier_type TEXT NOT NULL,
    identifier_value TEXT NOT NULL,
    verified BOOLEAN DEFAULT FALSE,
    added_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Constraints
    CONSTRAINT valid_identifier_type CHECK (
        identifier_type IN ('email', 'phone', 'name')
    ),
    CONSTRAINT unique_identifier UNIQUE (customer_id, identifier_value)
);

-- Indexes for customer_identifiers table
CREATE INDEX idx_identifiers_customer ON customer_identifiers(customer_id);
CREATE INDEX idx_identifiers_value ON customer_identifiers(identifier_value);
CREATE INDEX idx_identifiers_type ON customer_identifiers(identifier_type);
CREATE INDEX idx_identifiers_added ON customer_identifiers(added_at DESC);

-- Composite index for lookups
CREATE INDEX idx_identifiers_type_value ON customer_identifiers(identifier_type, identifier_value);

-- Comments
COMMENT ON TABLE customer_identifiers IS 'Additional identifiers linked to customers for cross-channel matching';
COMMENT ON COLUMN customer_identifiers.customer_id IS 'Reference to customer record';
COMMENT ON COLUMN customer_identifiers.identifier_type IS 'Type of identifier: email, phone, or name';
COMMENT ON COLUMN customer_identifiers.identifier_value IS 'Identifier value (normalized)';
COMMENT ON COLUMN customer_identifiers.verified IS 'Whether identifier has been verified';

---
-- Table: conversation_history
-- Message history across all channels
---

CREATE TABLE conversation_history (
    id SERIAL PRIMARY KEY,
    customer_id UUID NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    channel TEXT NOT NULL,
    message_text TEXT NOT NULL,
    message_type TEXT NOT NULL,
    sentiment_score FLOAT,
    escalated BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb,

    -- Constraints
    CONSTRAINT valid_channel CHECK (
        channel IN ('email', 'whatsapp', 'web_form')
    ),
    CONSTRAINT valid_message_type CHECK (
        message_type IN ('customer', 'agent', 'system')
    ),
    CONSTRAINT valid_sentiment CHECK (
        sentiment_score IS NULL OR (sentiment_score >= 0 AND sentiment_score <= 1)
    )
);

-- Indexes for conversation_history table
CREATE INDEX idx_history_customer ON conversation_history(customer_id);
CREATE INDEX idx_history_created ON conversation_history(created_at DESC);
CREATE INDEX idx_history_channel ON conversation_history(channel);
CREATE INDEX idx_history_escalated ON conversation_history(escalated) WHERE escalated = TRUE;

-- Composite indexes for common queries
CREATE INDEX idx_history_customer_created ON conversation_history(customer_id, created_at DESC);
CREATE INDEX idx_history_customer_channel ON conversation_history(customer_id, channel);

-- Comments
COMMENT ON TABLE conversation_history IS 'Message history across all communication channels';
COMMENT ON COLUMN conversation_history.customer_id IS 'Reference to customer record';
COMMENT ON COLUMN conversation_history.channel IS 'Communication channel: email, whatsapp, or web_form';
COMMENT ON COLUMN conversation_history.message_text IS 'Message content';
COMMENT ON COLUMN conversation_history.message_type IS 'Message type: customer, agent, or system';
COMMENT ON COLUMN conversation_history.sentiment_score IS 'Sentiment score (0-1, where 0=negative, 1=positive)';
COMMENT ON COLUMN conversation_history.escalated IS 'Whether message triggered escalation';

---
-- Table: customer_consents
-- GDPR/CCPA consent tracking
---

CREATE TABLE customer_consents (
    id SERIAL PRIMARY KEY,
    customer_id UUID NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    consent_type TEXT NOT NULL,
    granted BOOLEAN NOT NULL,
    granted_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,
    ip_address INET,
    user_agent TEXT,

    -- Constraints
    CONSTRAINT valid_consent_type CHECK (
        consent_type IN ('service_provision', 'cross_channel_linking', 'extended_retention', 'marketing', 'analytics')
    )
);

-- Indexes for customer_consents table
CREATE INDEX idx_consents_customer ON customer_consents(customer_id);
CREATE INDEX idx_consents_type ON customer_consents(consent_type);
CREATE INDEX idx_consents_granted ON customer_consents(granted_at DESC);

-- Composite index for consent checks
CREATE INDEX idx_consents_customer_type ON customer_consents(customer_id, consent_type, granted_at DESC);

-- Comments
COMMENT ON TABLE customer_consents IS 'GDPR/CCPA consent tracking';
COMMENT ON COLUMN customer_consents.consent_type IS 'Type of consent granted';
COMMENT ON COLUMN customer_consents.granted IS 'Whether consent was granted (true) or revoked (false)';
COMMENT ON COLUMN customer_consents.expires_at IS 'Consent expiration timestamp (NULL = no expiration)';

---
-- Table: audit_log
-- Audit trail for data access and modifications
---

CREATE TABLE audit_log (
    id SERIAL PRIMARY KEY,
    event_type TEXT NOT NULL,
    customer_id UUID,
    user_id TEXT,
    action TEXT NOT NULL,
    details JSONB DEFAULT '{}'::jsonb,
    ip_address INET,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Constraints
    CONSTRAINT valid_event_type CHECK (
        event_type IN ('data_access', 'data_modification', 'data_deletion', 'data_export', 'consent_change', 'identifier_link')
    )
);

-- Indexes for audit_log table
CREATE INDEX idx_audit_customer ON audit_log(customer_id) WHERE customer_id IS NOT NULL;
CREATE INDEX idx_audit_event ON audit_log(event_type);
CREATE INDEX idx_audit_created ON audit_log(created_at DESC);
CREATE INDEX idx_audit_user ON audit_log(user_id) WHERE user_id IS NOT NULL;

-- Comments
COMMENT ON TABLE audit_log IS 'Audit trail for compliance and security';
COMMENT ON COLUMN audit_log.event_type IS 'Type of event being logged';
COMMENT ON COLUMN audit_log.customer_id IS 'Customer affected by event (if applicable)';
COMMENT ON COLUMN audit_log.user_id IS 'User who performed action';
COMMENT ON COLUMN audit_log.action IS 'Description of action taken';
COMMENT ON COLUMN audit_log.details IS 'Additional event details (JSON)';

---
-- Functions and Triggers
---

-- Function: Update last_seen timestamp
CREATE OR REPLACE FUNCTION update_customer_last_seen()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE customers
    SET last_seen = NEW.created_at,
        total_messages = total_messages + 1
    WHERE customer_id = NEW.customer_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger: Update last_seen on new message
CREATE TRIGGER trigger_update_last_seen
AFTER INSERT ON conversation_history
FOR EACH ROW
EXECUTE FUNCTION update_customer_last_seen();

-- Function: Audit customer data access
CREATE OR REPLACE FUNCTION audit_customer_access()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO audit_log (event_type, customer_id, action, details)
    VALUES ('data_access', NEW.customer_id, 'Customer record accessed', jsonb_build_object('table', TG_TABLE_NAME));
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Function: Audit customer data modification
CREATE OR REPLACE FUNCTION audit_customer_modification()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO audit_log (event_type, customer_id, action, details)
    VALUES (
        'data_modification',
        NEW.customer_id,
        'Customer record modified',
        jsonb_build_object(
            'table', TG_TABLE_NAME,
            'old_values', row_to_json(OLD),
            'new_values', row_to_json(NEW)
        )
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger: Audit customer updates
CREATE TRIGGER trigger_audit_customer_update
AFTER UPDATE ON customers
FOR EACH ROW
EXECUTE FUNCTION audit_customer_modification();

-- Function: Audit customer deletion
CREATE OR REPLACE FUNCTION audit_customer_deletion()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO audit_log (event_type, customer_id, action, details)
    VALUES (
        'data_deletion',
        OLD.customer_id,
        'Customer record deleted',
        jsonb_build_object('deleted_data', row_to_json(OLD))
    );
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

-- Trigger: Audit customer deletions
CREATE TRIGGER trigger_audit_customer_delete
BEFORE DELETE ON customers
FOR EACH ROW
EXECUTE FUNCTION audit_customer_deletion();

---
-- Views
---

-- View: Customer summary with identifier count
CREATE OR REPLACE VIEW customer_summary AS
SELECT
    c.customer_id,
    c.primary_email,
    c.primary_phone,
    c.name,
    c.created_at,
    c.last_seen,
    c.total_messages,
    COUNT(DISTINCT ci.identifier_value) as identifier_count,
    COUNT(DISTINCT ch.channel) as channel_count,
    ARRAY_AGG(DISTINCT ch.channel) FILTER (WHERE ch.channel IS NOT NULL) as channels_used
FROM customers c
LEFT JOIN customer_identifiers ci ON c.customer_id = ci.customer_id
LEFT JOIN conversation_history ch ON c.customer_id = ch.customer_id
GROUP BY c.customer_id;

COMMENT ON VIEW customer_summary IS 'Customer summary with identifier and channel statistics';

-- View: Recent conversations (last 10 per customer)
CREATE OR REPLACE VIEW recent_conversations AS
SELECT
    ch.*,
    c.name as customer_name,
    c.primary_email,
    ROW_NUMBER() OVER (PARTITION BY ch.customer_id ORDER BY ch.created_at DESC) as row_num
FROM conversation_history ch
JOIN customers c ON ch.customer_id = c.customer_id;

COMMENT ON VIEW recent_conversations IS 'Recent conversations with customer context';

---
-- Data Retention Functions
---

-- Function: Clean up expired conversation history
CREATE OR REPLACE FUNCTION cleanup_expired_conversations(retention_days INTEGER DEFAULT 90)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM conversation_history
    WHERE created_at < NOW() - (retention_days || ' days')::INTERVAL;

    GET DIAGNOSTICS deleted_count = ROW_COUNT;

    INSERT INTO audit_log (event_type, action, details)
    VALUES (
        'data_deletion',
        'Automated cleanup of expired conversations',
        jsonb_build_object('deleted_count', deleted_count, 'retention_days', retention_days)
    );

    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION cleanup_expired_conversations IS 'Delete conversation history older than retention period';

-- Function: Anonymize customer data
CREATE OR REPLACE FUNCTION anonymize_customer(p_customer_id UUID)
RETURNS BOOLEAN AS $$
BEGIN
    -- Anonymize customer record
    UPDATE customers
    SET
        primary_email = 'anonymized_' || customer_id || '@example.com',
        primary_phone = NULL,
        name = 'Anonymized User',
        metadata = '{}'::jsonb
    WHERE customer_id = p_customer_id;

    -- Anonymize conversation history
    UPDATE conversation_history
    SET message_text = '[ANONYMIZED]'
    WHERE customer_id = p_customer_id;

    -- Delete identifiers
    DELETE FROM customer_identifiers
    WHERE customer_id = p_customer_id;

    -- Log anonymization
    INSERT INTO audit_log (event_type, customer_id, action)
    VALUES ('data_modification', p_customer_id, 'Customer data anonymized');

    RETURN TRUE;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION anonymize_customer IS 'Anonymize customer data while preserving analytics';

---
-- Helper Functions
---

-- Function: Find customer by email
CREATE OR REPLACE FUNCTION find_customer_by_email(p_email TEXT)
RETURNS UUID AS $$
DECLARE
    v_customer_id UUID;
BEGIN
    SELECT customer_id INTO v_customer_id
    FROM customers
    WHERE LOWER(primary_email) = LOWER(TRIM(p_email))
    LIMIT 1;

    RETURN v_customer_id;
END;
$$ LANGUAGE plpgsql;

-- Function: Find customer by phone
CREATE OR REPLACE FUNCTION find_customer_by_phone(p_phone TEXT)
RETURNS UUID AS $$
DECLARE
    v_customer_id UUID;
BEGIN
    SELECT customer_id INTO v_customer_id
    FROM customers
    WHERE primary_phone = p_phone
    LIMIT 1;

    RETURN v_customer_id;
END;
$$ LANGUAGE plpgsql;

-- Function: Link identifier to customer
CREATE OR REPLACE FUNCTION link_identifier(
    p_customer_id UUID,
    p_identifier_type TEXT,
    p_identifier_value TEXT,
    p_verified BOOLEAN DEFAULT FALSE
)
RETURNS BOOLEAN AS $$
BEGIN
    INSERT INTO customer_identifiers (customer_id, identifier_type, identifier_value, verified)
    VALUES (p_customer_id, p_identifier_type, p_identifier_value, p_verified)
    ON CONFLICT (customer_id, identifier_value) DO NOTHING;

    -- Log identifier linking
    INSERT INTO audit_log (event_type, customer_id, action, details)
    VALUES (
        'identifier_link',
        p_customer_id,
        'Identifier linked to customer',
        jsonb_build_object('type', p_identifier_type, 'verified', p_verified)
    );

    RETURN TRUE;
END;
$$ LANGUAGE plpgsql;

---
-- Sample Data (for testing)
---

-- Uncomment to insert sample data
/*
INSERT INTO customers (primary_email, name) VALUES
    ('sarah@example.com', 'Sarah Johnson'),
    ('john@example.com', 'John Smith');

INSERT INTO conversation_history (customer_id, channel, message_text, message_type, sentiment_score)
SELECT customer_id, 'email', 'How do I create a recurring task?', 'customer', 0.5
FROM customers WHERE primary_email = 'sarah@example.com';
*/

---
-- Grants (adjust based on your user roles)
---

-- Grant read access to application user
-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO app_user;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_user;

-- Grant write access to application user
-- GRANT INSERT, UPDATE, DELETE ON customers, customer_identifiers, conversation_history TO app_user;
