#!/usr/bin/env python3
"""
Sentiment Analysis Implementation

Real-time sentiment analysis for customer support messages.
Returns sentiment score, confidence, label, and detected emotions.

Purpose: Analyze customer message sentiment for escalation decisions
Inputs: message text, channel, conversation history
Outputs: sentiment score (0-1), confidence, label, escalation recommendation, emotions
"""

import asyncio
import json
import logging
import re
import time
from typing import List, Optional
from dataclasses import dataclass, asdict
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# Data Models
# ============================================================================

class Channel(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    WEB_FORM = "web_form"


@dataclass
class SentimentAnalysis:
    """Sentiment analysis result."""
    sentiment_score: float  # 0-1 scale (0=negative, 0.5=neutral, 1=positive)
    confidence: float  # 0-1 scale
    sentiment_label: str  # "negative", "neutral", "positive"
    escalation_recommended: bool  # True if score < 0.3
    detected_emotions: List[str]  # List of detected emotions
    analysis_time_ms: float  # Processing time


# ============================================================================
# Emotion Detection Patterns
# ============================================================================

ANGER_KEYWORDS = [
    "fuck", "fucking", "shit", "damn", "crap", "bullshit", "wtf",
    "terrible", "horrible", "awful", "worst", "useless", "worthless",
    "pathetic", "garbage", "trash", "joke", "ridiculous",
    "lawyer", "sue", "legal action", "attorney", "cancel", "refund",
    "unacceptable", "disgrace", "outrageous"
]

FRUSTRATION_KEYWORDS = [
    "again", "still", "yet", "another", "keep", "keeps", "always",
    "every time", "broken", "not working", "doesn't work", "won't work",
    "can't", "unable", "hours", "days", "weeks", "waiting",
    "tried everything", "nothing works", "disappointed", "frustrated",
    "annoyed", "irritated", "fed up", "tired of"
]

SATISFACTION_KEYWORDS = [
    "solved", "fixed", "working", "resolved", "works now", "all set",
    "great", "excellent", "perfect", "amazing", "wonderful", "fantastic",
    "awesome", "brilliant", "love", "impressed", "happy", "pleased",
    "satisfied", "exactly what", "just what"
]

GRATITUDE_KEYWORDS = [
    "thank", "thanks", "thank you", "thx", "ty", "appreciate",
    "appreciated", "grateful", "gratitude", "thankful", "helpful",
    "helped", "help", "assist", "support", "quick", "fast", "prompt"
]

CONFUSION_KEYWORDS = [
    "how", "what", "where", "when", "why", "which", "confused",
    "unclear", "don't understand", "not sure", "unsure", "uncertain",
    "mean", "means", "explain", "clarify"
]

URGENCY_KEYWORDS = [
    "urgent", "asap", "immediately", "right now", "emergency", "critical",
    "important", "deadline", "today", "tonight", "tomorrow", "soon",
    "quickly", "fast", "down", "outage", "production", "live",
    "customers affected"
]

POSITIVE_EMOJIS = ['😊', '😃', '😄', '👍', '❤️', '🎉', '✨', '🙏', '💯', '✅']
NEGATIVE_EMOJIS = ['😠', '😡', '😤', '🤬', '💔']


# ============================================================================
# Emotion Detection Functions
# ============================================================================

def detect_emotions(text: str) -> List[str]:
    """
    Detect emotions in text using keyword matching.

    Returns list of detected emotions.
    """
    text_lower = text.lower()
    emotions = []

    # Anger detection
    anger_count = sum(1 for kw in ANGER_KEYWORDS if kw in text_lower)
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    excessive_punct = text.count('!') >= 3
    negative_emoji = any(emoji in text for emoji in NEGATIVE_EMOJIS)

    if anger_count >= 2 or (anger_count >= 1 and (caps_ratio > 0.7 or excessive_punct or negative_emoji)):
        emotions.append("anger")

    # Frustration detection
    frustration_count = sum(1 for kw in FRUSTRATION_KEYWORDS if kw in text_lower)
    if frustration_count >= 2:
        emotions.append("frustration")

    # Satisfaction detection
    satisfaction_count = sum(1 for kw in SATISFACTION_KEYWORDS if kw in text_lower)
    positive_emoji = any(emoji in text for emoji in POSITIVE_EMOJIS)
    if satisfaction_count >= 1 or positive_emoji:
        emotions.append("satisfaction")

    # Gratitude detection
    gratitude_count = sum(1 for kw in GRATITUDE_KEYWORDS if kw in text_lower)
    if gratitude_count >= 1:
        emotions.append("gratitude")

    # Confusion detection
    confusion_count = sum(1 for kw in CONFUSION_KEYWORDS if kw in text_lower)
    if confusion_count >= 2 and "?" in text:
        emotions.append("confusion")

    # Urgency detection
    urgency_count = sum(1 for kw in URGENCY_KEYWORDS if kw in text_lower)
    if urgency_count >= 2 or (urgency_count >= 1 and caps_ratio > 0.5):
        emotions.append("urgency")

    return emotions


# ============================================================================
# VADER Sentiment Analyzer (Fallback)
# ============================================================================

def vader_sentiment_analysis(text: str) -> tuple[float, float]:
    """
    Simple rule-based sentiment analysis (VADER-like).

    Returns:
        (sentiment_score, confidence)
    """
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        analyzer = SentimentIntensityAnalyzer()
        scores = analyzer.polarity_scores(text)

        # Convert compound score (-1 to 1) to 0-1 scale
        sentiment_score = (scores['compound'] + 1) / 2

        # Calculate confidence from score distribution
        compound_abs = abs(scores['compound'])
        pos_neg_ratio = min(scores['pos'], scores['neg']) / max(scores['pos'], scores['neg'], 0.01)
        mixed_penalty = pos_neg_ratio * 0.2
        confidence = max(0.0, min(1.0, compound_abs - mixed_penalty))

        return sentiment_score, confidence

    except ImportError:
        logger.warning("vaderSentiment not installed, using simple keyword matching")
        return simple_keyword_sentiment(text)


def simple_keyword_sentiment(text: str) -> tuple[float, float]:
    """
    Fallback: Simple keyword-based sentiment.

    Returns:
        (sentiment_score, confidence)
    """
    text_lower = text.lower()

    # Count positive and negative keywords
    positive_count = sum(1 for kw in SATISFACTION_KEYWORDS + GRATITUDE_KEYWORDS if kw in text_lower)
    negative_count = sum(1 for kw in ANGER_KEYWORDS + FRUSTRATION_KEYWORDS if kw in text_lower)

    total_count = positive_count + negative_count

    if total_count == 0:
        return 0.5, 0.3  # Neutral with low confidence

    # Calculate score
    sentiment_score = positive_count / total_count
    confidence = min(total_count * 0.2, 0.8)

    return sentiment_score, confidence


# ============================================================================
# Channel-Aware Adjustments
# ============================================================================

def apply_channel_adjustment(
    base_score: float,
    text: str,
    channel: Channel
) -> float:
    """Apply channel-specific sentiment adjustments."""

    score = base_score

    # Calculate indicators
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    exclamation_count = text.count('!')
    question_count = text.count('?')

    if channel == Channel.EMAIL:
        # Email: Formal context, ALL CAPS is strong negative
        if caps_ratio > 0.7:
            score -= 0.15
        if exclamation_count >= 3:
            score -= 0.10
        if question_count >= 3:
            score -= 0.05

    elif channel == Channel.WHATSAPP:
        # WhatsApp: Casual context, adjust baseline up
        score += 0.05

        # ALL CAPS less severe in chat
        if caps_ratio > 0.7:
            score -= 0.05

        # Emoji boost
        if any(emoji in text for emoji in POSITIVE_EMOJIS):
            score += 0.05
        if any(emoji in text for emoji in NEGATIVE_EMOJIS):
            score -= 0.10

    elif channel == Channel.WEB_FORM:
        # Web Form: Semi-formal, moderate adjustments
        if caps_ratio > 0.7:
            score -= 0.10
        if exclamation_count >= 3:
            score -= 0.08

    return max(0.0, min(1.0, score))


# ============================================================================
# Main Sentiment Analysis Function
# ============================================================================

async def sentiment_analysis(
    message_text: str,
    channel: str = "email",
    conversation_history: Optional[List[str]] = None
) -> SentimentAnalysis:
    """
    Main sentiment analysis function.

    Analyzes customer message sentiment with channel-aware interpretation.

    Args:
        message_text: Customer message to analyze
        channel: Source channel (email/whatsapp/web_form)
        conversation_history: Previous messages for context

    Returns:
        SentimentAnalysis with score, confidence, label, and emotions
    """
    start_time = time.time()

    # Validate input
    if not message_text or not message_text.strip():
        return SentimentAnalysis(
            sentiment_score=0.5,
            confidence=0.3,
            sentiment_label="neutral",
            escalation_recommended=False,
            detected_emotions=[],
            analysis_time_ms=0
        )

    # Normalize channel
    try:
        channel_enum = Channel(channel.lower())
    except ValueError:
        channel_enum = Channel.EMAIL

    # Preprocess text
    text = message_text.strip()

    # Perform sentiment analysis (using VADER as primary for now)
    base_score, base_confidence = vader_sentiment_analysis(text)

    # Apply channel adjustments
    adjusted_score = apply_channel_adjustment(base_score, text, channel_enum)

    # Detect emotions
    emotions = detect_emotions(text)

    # Adjust score based on emotions
    if "anger" in emotions:
        adjusted_score -= 0.20
    if "frustration" in emotions:
        adjusted_score -= 0.10
    if "satisfaction" in emotions:
        adjusted_score += 0.15
    if "gratitude" in emotions:
        adjusted_score += 0.10

    # Clamp score
    adjusted_score = max(0.0, min(1.0, adjusted_score))

    # Adjust confidence based on message length
    word_count = len(text.split())
    if word_count < 5:
        base_confidence -= 0.15
    elif word_count < 10:
        base_confidence -= 0.10
    elif word_count > 100:
        base_confidence += 0.05

    # Adjust confidence based on conversation history
    if conversation_history and len(conversation_history) > 0:
        base_confidence += 0.05

    confidence = max(0.0, min(1.0, base_confidence))

    # Determine sentiment label
    if adjusted_score < 0.3:
        sentiment_label = "negative"
    elif adjusted_score < 0.6:
        sentiment_label = "neutral"
    else:
        sentiment_label = "positive"

    # Escalation recommendation
    escalation_recommended = adjusted_score < 0.3

    elapsed_ms = (time.time() - start_time) * 1000

    logger.info(f"Sentiment analysis completed: score={adjusted_score:.2f}, label={sentiment_label}, time={elapsed_ms:.2f}ms")

    return SentimentAnalysis(
        sentiment_score=adjusted_score,
        confidence=confidence,
        sentiment_label=sentiment_label,
        escalation_recommended=escalation_recommended,
        detected_emotions=emotions,
        analysis_time_ms=elapsed_ms
    )


# ============================================================================
# CLI Interface
# ============================================================================

async def main():
    """CLI interface for testing."""
    import argparse

    parser = argparse.ArgumentParser(description="Sentiment Analysis")
    parser.add_argument("--message", required=True, help="Message to analyze")
    parser.add_argument("--channel", default="email", choices=["email", "whatsapp", "web_form"], help="Source channel")

    args = parser.parse_args()

    result = await sentiment_analysis(
        message_text=args.message,
        channel=args.channel
    )

    # Print results as JSON
    output = {
        "sentiment_score": result.sentiment_score,
        "confidence": result.confidence,
        "sentiment_label": result.sentiment_label,
        "escalation_recommended": result.escalation_recommended,
        "detected_emotions": result.detected_emotions,
        "analysis_time_ms": result.analysis_time_ms
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
