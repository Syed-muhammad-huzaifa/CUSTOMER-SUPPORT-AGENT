"""
conversation.py — Conversation memory and context tracking.

Tracks conversation history, sentiment, topics, resolution status,
and cross-channel continuity for each customer.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime, timezone
import uuid


@dataclass
class Message:
    """A single message in a conversation."""
    message_id: str
    timestamp: str
    channel: str
    content: str
    is_customer: bool  # True if from customer, False if from agent
    escalated: bool = False
    escalation_reason: Optional[str] = None


@dataclass
class ChannelSwitch:
    """Record of a customer switching channels."""
    from_channel: str
    to_channel: str
    timestamp: str


@dataclass
class ConversationContext:
    """
    Complete conversation context for a customer.
    Tracks history, sentiment, topics, and resolution status.
    """
    customer_id: str  # Email address (primary key)
    conversation_id: str
    messages: List[Message] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    sentiment_score: float = 0.0  # -1.0 (negative) to 1.0 (positive)
    resolution_status: str = "pending"  # pending | solved | escalated
    original_channel: str = ""
    current_channel: str = ""
    channel_switches: List[ChannelSwitch] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""

    # Customer identifiers (for cross-channel linking)
    email: Optional[str] = None
    phone: Optional[str] = None
    display_name: Optional[str] = None


class ConversationManager:
    """
    Manages conversation contexts for all customers.
    In-memory storage for prototype. Use Redis/PostgreSQL for production.
    """

    def __init__(self):
        # Primary storage: email -> ConversationContext
        self._conversations: Dict[str, ConversationContext] = {}

        # Cross-channel mapping: phone -> email
        self._phone_to_email: Dict[str, str] = {}

    def get_or_create(self, customer_id: str, channel: str,
                      phone: Optional[str] = None,
                      display_name: Optional[str] = None) -> ConversationContext:
        """
        Get existing conversation or create new one.
        Handles cross-channel identity resolution.
        """
        # If phone provided, check if we have an email mapping
        if phone and phone in self._phone_to_email:
            customer_id = self._phone_to_email[phone]

        # Get or create conversation
        if customer_id not in self._conversations:
            now = datetime.now(timezone.utc).isoformat()
            ctx = ConversationContext(
                customer_id=customer_id,
                conversation_id=str(uuid.uuid4()),
                original_channel=channel,
                current_channel=channel,
                created_at=now,
                updated_at=now,
                email=customer_id if '@' in customer_id else None,
                phone=phone,
                display_name=display_name,
            )
            self._conversations[customer_id] = ctx

            # Create phone mapping if provided
            if phone:
                self._phone_to_email[phone] = customer_id
        else:
            ctx = self._conversations[customer_id]

            # Update phone mapping if new phone provided
            if phone and phone not in self._phone_to_email:
                self._phone_to_email[phone] = customer_id
                ctx.phone = phone

            # Track channel switch
            if ctx.current_channel != channel:
                ctx.channel_switches.append(ChannelSwitch(
                    from_channel=ctx.current_channel,
                    to_channel=channel,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                ))
                ctx.current_channel = channel

        return ctx

    def add_message(self, customer_id: str, message: Message):
        """Add a message to conversation history."""
        if customer_id in self._conversations:
            ctx = self._conversations[customer_id]
            ctx.messages.append(message)
            ctx.updated_at = datetime.now(timezone.utc).isoformat()

            # Keep only last 20 messages (memory limit)
            if len(ctx.messages) > 20:
                ctx.messages = ctx.messages[-20:]

    def update_sentiment(self, customer_id: str, sentiment_delta: float):
        """
        Update sentiment score based on interaction.
        sentiment_delta: -1.0 to 1.0 (negative to positive)
        """
        if customer_id in self._conversations:
            ctx = self._conversations[customer_id]
            # Weighted average: 70% previous, 30% new
            ctx.sentiment_score = 0.7 * ctx.sentiment_score + 0.3 * sentiment_delta
            # Clamp to [-1.0, 1.0]
            ctx.sentiment_score = max(-1.0, min(1.0, ctx.sentiment_score))

    def add_topic(self, customer_id: str, topic: str):
        """Add a topic to the conversation."""
        if customer_id in self._conversations:
            ctx = self._conversations[customer_id]
            if topic not in ctx.topics:
                ctx.topics.append(topic)

    def set_resolution_status(self, customer_id: str, status: str):
        """Update resolution status: pending | solved | escalated"""
        if customer_id in self._conversations:
            ctx = self._conversations[customer_id]
            ctx.resolution_status = status
            ctx.updated_at = datetime.now(timezone.utc).isoformat()

    def get_context(self, customer_id: str) -> Optional[ConversationContext]:
        """Get conversation context for a customer."""
        return self._conversations.get(customer_id)

    def get_recent_messages(self, customer_id: str, limit: int = 5) -> List[Message]:
        """Get recent messages from conversation history."""
        ctx = self.get_context(customer_id)
        if ctx:
            return ctx.messages[-limit:]
        return []

    def link_phone_to_email(self, phone: str, email: str):
        """Manually link a phone number to an email address."""
        self._phone_to_email[phone] = email

        # If conversation exists for phone, migrate to email
        if phone in self._conversations:
            phone_ctx = self._conversations[phone]
            if email in self._conversations:
                # Merge conversations
                email_ctx = self._conversations[email]
                email_ctx.messages.extend(phone_ctx.messages)
                email_ctx.topics.extend([t for t in phone_ctx.topics if t not in email_ctx.topics])
            else:
                # Move conversation to email key
                self._conversations[email] = phone_ctx
                phone_ctx.customer_id = email
                phone_ctx.email = email

            # Remove old phone key
            del self._conversations[phone]


# Global conversation manager instance
_manager = ConversationManager()


def get_manager() -> ConversationManager:
    """Get the global conversation manager instance."""
    return _manager


def calculate_sentiment(content: str, escalated: bool,
                       has_negative_keywords: bool,
                       has_positive_keywords: bool) -> float:
    """
    Calculate sentiment score for a message.
    Returns: -1.0 (very negative) to 1.0 (very positive)
    """
    score = 0.0

    # Escalation = negative sentiment
    if escalated:
        score -= 0.5

    # Negative keywords
    if has_negative_keywords:
        score -= 0.3

    # Positive keywords
    if has_positive_keywords:
        score += 0.4

    # Exclamation marks (context-dependent)
    exclamations = content.count('!')
    if exclamations >= 3:
        # Multiple exclamations with negative = very frustrated
        if has_negative_keywords:
            score -= 0.3
        # Multiple exclamations with positive = enthusiastic
        elif has_positive_keywords:
            score += 0.2

    # Question marks (neutral to slightly positive - customer is engaged)
    if '?' in content:
        score += 0.1

    # Thank you / acknowledgment = positive
    if any(word in content.lower() for word in ['thank', 'thanks', 'appreciate', 'grateful']):
        score += 0.5

    return max(-1.0, min(1.0, score))


def extract_topics(kb_results, escalation_reason: Optional[str]) -> List[str]:
    """
    Extract topics from KB search results and escalation reason.
    Returns list of topic strings for reporting.
    """
    topics = []

    # Add escalation reason as topic
    if escalation_reason:
        topics.append(escalation_reason)

    # Add KB section titles as topics
    for result in kb_results[:3]:  # Top 3 results
        # Clean up section title
        title = result.section_title.lower()
        # Remove common words
        title = title.replace('how do i', '').replace('how to', '').strip()
        if title and len(title) > 3:
            topics.append(title)

    return topics
