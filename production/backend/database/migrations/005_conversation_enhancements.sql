-- Migration 005: Conversation & ticket enhancements
-- Implements proper thread-based conversation continuity and deduplication

-- 1. Add external_thread_id to conversations (replaces metadata JSON lookup)
ALTER TABLE conversations
    ADD COLUMN IF NOT EXISTS external_thread_id VARCHAR(255),
    ADD COLUMN IF NOT EXISTS current_ticket_id UUID REFERENCES tickets(id) ON DELETE SET NULL;

-- Index for fast thread-based lookup
CREATE INDEX IF NOT EXISTS idx_conversations_thread_id
    ON conversations(external_thread_id)
    WHERE external_thread_id IS NOT NULL;

-- Index for customer + status lookups
CREATE INDEX IF NOT EXISTS idx_conversations_customer_status
    ON conversations(customer_id, status);

-- 2. Partial unique index on messages.channel_message_id (DB-level dedup)
--    Partial because channel_message_id is nullable
CREATE UNIQUE INDEX IF NOT EXISTS idx_messages_channel_message_id_unique
    ON messages(channel_message_id)
    WHERE channel_message_id IS NOT NULL;

-- 3. Index on tickets for open-ticket-per-conversation lookup
CREATE INDEX IF NOT EXISTS idx_tickets_conversation_status
    ON tickets(conversation_id, status);

-- 4. Backfill external_thread_id from metadata for existing rows
UPDATE conversations
SET external_thread_id = metadata->>'gmail_thread_id'
WHERE metadata->>'gmail_thread_id' IS NOT NULL
  AND external_thread_id IS NULL;
