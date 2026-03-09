---
name: sentiment-analysis
description: Analyzes customer message sentiment in real-time to detect frustration, anger, or satisfaction levels with channel-aware interpretation and escalation recommendations. This skill should be used when building customer support agents that need to identify negative sentiment for escalation decisions or track customer satisfaction metrics.
---

# Sentiment Analysis Skill

Real-time sentiment analysis for customer support messages with **channel-aware interpretation** and **escalation recommendations**.

## What This Skill Does

- Analyzes sentiment of customer messages in real-time
- Returns sentiment score (0-1 scale), confidence, and label
- Detects specific emotions (anger, frustration, satisfaction, gratitude)
- Recommends escalation for negative sentiment (score < 0.3)
- Adjusts interpretation based on channel (email vs WhatsApp vs web form)
- Considers conversation history for context-aware analysis
- Handles edge cases (empty messages, very short text, mixed sentiment)

## What This Skill Does NOT Do

- Generate responses to customers (use Channel Adaptation Skill)
- Make final escalation decisions (use Escalation Decision Skill)
- Retrieve customer history (use Customer Identification Skill)
- Modify or store sentiment data (caller handles persistence)
- Translate messages (assumes English input)
- Detect sarcasm reliably (known limitation)

---

## Before Implementation

Gather context to ensure successful implementation:

| Source | Gather |
|--------|--------|
| **Codebase** | Existing sentiment models, ML infrastructure, API structure |
| **Conversation** | Model preferences (transformer vs VADER), performance requirements |
| **Skill References** | Sentiment analysis patterns from `references/` (models, channel adjustments) |
| **User Guidelines** | Project-specific thresholds, logging standards, error handling patterns |

Ensure all required context is gathered before implementing.
Only ask user for THEIR specific requirements (domain expertise is in this skill).

---

## Implementation Workflow

### Step 1: Input Validation and Preprocessing

```
Input: message_text, channel?, conversation_history?
  ↓
Validate message_text
  - Empty or None? → Return neutral with low confidence
  - Very short (<5 words)? → Flag for simple keyword matching
  ↓
Preprocess text
  - Normalize whitespace
  - Preserve capitalization (ALL CAPS = indicator)
  - Preserve punctuation (!!!, ??? = indicators)
  - Extract emojis separately
  ↓
Extract channel context
  - Email: Formal, longer messages
  - WhatsApp: Casual, shorter, more emojis
  - Web Form: Semi-formal, structured
```

### Step 2: Sentiment Analysis

```
Preprocessed text ready
  ↓
Primary: Transformer-based analysis
  - Model: distilbert-base-uncased-finetuned-sst-2-english
  - Input: preprocessed text
  - Output: sentiment logits + confidence
  ↓
Fallback: VADER sentiment analyzer
  - If transformer unavailable or error
  - Fast, rule-based analysis
  - Good for simple cases
  ↓
Calculate base sentiment score (0-1)
  - 0.0 = very negative
  - 0.5 = neutral
  - 1.0 = very positive
```

### Step 3: Channel-Aware Adjustment

```
Base sentiment score calculated
  ↓
Apply channel adjustments
  - WhatsApp: +0.05 to score (casual tone is normal)
  - Email: No adjustment (formal baseline)
  - Web Form: No adjustment (semi-formal baseline)
  ↓
Detect ALL CAPS usage
  - Email with >70% caps → -0.15 to score (shouting)
  - WhatsApp with caps → -0.05 (less severe)
  ↓
Detect excessive punctuation
  - 3+ exclamation marks → -0.10 to score
  - 3+ question marks → -0.05 to score
```

### Step 4: Emotion Detection

```
Adjusted sentiment score ready
  ↓
Detect specific emotions using keyword patterns
  - Anger: "terrible", "awful", "useless", "broken", profanity
  - Frustration: "why", "still", "again", "not working"
  - Satisfaction: "great", "excellent", "perfect", "solved"
  - Gratitude: "thank", "appreciate", "helpful"
  ↓
Analyze emojis
  - Positive: 😊, 👍, ❤️, 🎉 → boost positive emotions
  - Negative: 😠, 😡, 😤 → boost anger/frustration
  ↓
Return detected_emotions list
```

### Step 5: Context Enhancement (Optional)

```
If conversation_history provided
  ↓
Analyze sentiment trend
  - Previous messages negative? → Current neutral may be improvement
  - Previous messages positive? → Current negative is significant drop
  ↓
Adjust confidence based on context
  - Consistent sentiment → +0.10 confidence
  - Sudden change → -0.05 confidence (less certain)
```

### Step 6: Escalation Recommendation

```
Final sentiment score calculated
  ↓
Apply escalation threshold
  - Score < 0.3 → escalation_recommended = true
  - Score >= 0.3 → escalation_recommended = false
  ↓
Determine sentiment_label
  - 0.0 - 0.3: "negative"
  - 0.3 - 0.6: "neutral"
  - 0.6 - 1.0: "positive"
  ↓
Return SentimentAnalysis result
```

---

## Integration Patterns

### As MCP Tool

```python
from mcp.server import Server
from mcp.types import Tool, TextContent

server = Server("customer-success-fte")

@server.tool("analyze_sentiment")
async def analyze_sentiment(
    message_text: str,
    channel: str = "email",
    conversation_history: list = None
) -> str:
    """Analyze customer message sentiment with channel-aware interpretation."""
    result = await sentiment_analysis(
        message_text=message_text,
        channel=channel,
        conversation_history=conversation_history
    )
    return json.dumps(result)
```

### As OpenAI Agents SDK Function Tool

```python
from agents import function_tool
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

class Channel(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    WEB_FORM = "web_form"

class SentimentAnalysisInput(BaseModel):
    message_text: str = Field(description="Customer message to analyze")
    channel: Optional[Channel] = Field(Channel.EMAIL, description="Source channel")
    conversation_history: Optional[List[str]] = Field(None, description="Previous messages")

class SentimentAnalysisOutput(BaseModel):
    sentiment_score: float = Field(description="Sentiment score 0-1")
    confidence: float = Field(description="Model confidence 0-1")
    sentiment_label: str = Field(description="negative/neutral/positive")
    escalation_recommended: bool = Field(description="True if score < 0.3")
    detected_emotions: List[str] = Field(description="List of detected emotions")

@function_tool
async def analyze_sentiment(input: SentimentAnalysisInput) -> SentimentAnalysisOutput:
    """Analyze customer message sentiment for escalation decisions."""
    return await sentiment_analysis(**input.dict())
```

---

## Error Handling

| Error | Detection | Response |
|-------|-----------|----------|
| Empty message | `not message_text or not message_text.strip()` | Return neutral (0.5) with low confidence (0.3) |
| Very short message | `len(message_text.split()) < 5` | Use keyword matching only, lower confidence |
| Model unavailable | Exception during transformer inference | Fallback to VADER analyzer |
| Invalid channel | Channel not in enum | Default to "email" baseline |
| Malformed history | Invalid conversation_history format | Ignore history, analyze message only |

---

## Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| Response time | <1 second | End-to-end analysis time |
| Accuracy (negative) | >90% | True positive rate on negative sentiment |
| False positive rate | <10% | Incorrectly flagged as negative |
| False negative rate | <5% | Missed negative sentiment (critical) |
| Confidence calibration | Aligned | Confidence matches actual accuracy |

---

## Testing Strategy

Use test cases from `assets/test-cases.json`:

```python
# Test negative sentiment detection
result = analyze("THIS IS UNACCEPTABLE – YOUR PRODUCT IS BROKEN")
assert result["sentiment_score"] < 0.3
assert result["escalation_recommended"] is True
assert "anger" in result["detected_emotions"]

# Test positive sentiment
result = analyze("Thanks for the quick help!")
assert result["sentiment_score"] > 0.7
assert result["escalation_recommended"] is False
assert "gratitude" in result["detected_emotions"]

# Test neutral sentiment
result = analyze("How do I create a task?")
assert 0.4 <= result["sentiment_score"] <= 0.6
assert result["escalation_recommended"] is False

# Test channel adjustment (WhatsApp casual)
result = analyze("hey can u help me", channel="whatsapp")
assert result["sentiment_score"] >= 0.45  # Casual tone adjusted

# Test empty message handling
result = analyze("")
assert result["sentiment_score"] == 0.5
assert result["confidence"] < 0.5
```

---

## Implementation Checklist

Before deploying, verify:

- [ ] Transformer model loaded and tested (distilbert-sst-2)
- [ ] VADER fallback configured and working
- [ ] Channel adjustments calibrated (+0.05 for WhatsApp)
- [ ] ALL CAPS detection working (>70% threshold)
- [ ] Excessive punctuation detection (3+ marks)
- [ ] Emotion keyword patterns comprehensive
- [ ] Emoji detection and interpretation working
- [ ] Escalation threshold validated (0.3 cutoff)
- [ ] Conversation history context enhancement tested
- [ ] Error handling covers all edge cases
- [ ] Performance meets <1 second target
- [ ] Test suite passes with >90% accuracy on negative detection
- [ ] False negative rate <5% (critical for escalation)
- [ ] Integration tested with MCP server and OpenAI SDK

---

## Reference Files

| File | Purpose |
|------|---------|
| `references/sentiment-models.md` | Transformer models, VADER, model selection guidance |
| `references/channel-adjustments.md` | Channel-specific interpretation rules and thresholds |
| `references/emotion-patterns.md` | Keyword patterns for emotion detection |
| `scripts/analyze_sentiment.py` | Reference implementation with transformer + VADER |
| `assets/test-cases.json` | Test cases from sample customer tickets |

---

## Quick Start

When implementing sentiment analysis:

1. **Choose your approach** based on requirements:
   - Fast (<100ms): Use VADER or keyword matching
   - Accurate (>90%): Use transformer models (distilbert-sst-2)
   - Hybrid: VADER for short messages, transformer for long

2. **Apply channel adjustments** from `references/channel-adjustments.md`

3. **Detect emotions** using patterns from `references/emotion-patterns.md`

4. **Return structured output**:
   ```json
   {
     "sentiment_score": 0.25,
     "confidence": 0.85,
     "sentiment_label": "negative",
     "escalation_recommended": true,
     "detected_emotions": ["frustration", "anger"]
   }
   ```

**Implementation guidance**: See `references/sentiment-models.md` for model selection and `scripts/analyze_sentiment.py` for a reference implementation pattern.
