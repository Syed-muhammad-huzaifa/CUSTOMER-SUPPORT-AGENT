# Channel-Aware Sentiment Adjustments

Channel-specific interpretation rules and threshold adjustments for accurate sentiment analysis across email, WhatsApp, and web forms.

---

## Core Principle

**Different channels have different communication norms.** What appears negative in email may be neutral in WhatsApp.

| Channel | Tone | Length | Formality | Emoji Usage |
|---------|------|--------|-----------|-------------|
| Email | Formal | Long (100-500 words) | High | Rare |
| WhatsApp | Casual | Short (10-50 words) | Low | Common |
| Web Form | Semi-formal | Medium (50-200 words) | Medium | Occasional |

---

## Channel Adjustment Rules

### Email Channel

**Baseline:** No adjustment (this is the reference standard)

**Characteristics:**
- Formal language expected
- Complete sentences, proper grammar
- Longer explanations
- Professional tone

**Negative Indicators (stronger weight):**
- ALL CAPS usage (>70% of message)
- Formal complaint language ("I am writing to complain...")
- Legal threats ("I will contact my lawyer...")
- Excessive punctuation in formal context

**Adjustment Formula:**
```python
def adjust_email_sentiment(base_score: float, text: str) -> float:
    score = base_score

    # ALL CAPS detection (shouting in formal context)
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    if caps_ratio > 0.7:
        score -= 0.15  # Strong negative signal

    # Excessive punctuation
    if text.count('!') >= 3:
        score -= 0.10
    if text.count('?') >= 3:
        score -= 0.05

    return max(0.0, min(1.0, score))
```

**Example:**
```
Input: "THIS IS COMPLETELY UNACCEPTABLE!!!"
Base score: 0.15 (negative)
Caps penalty: -0.15
Punctuation penalty: -0.10
Final score: 0.0 (very negative) ✓ Correct
```

---

### WhatsApp Channel

**Baseline:** +0.05 adjustment (casual tone is normal)

**Characteristics:**
- Informal language ("hey", "u", "gonna")
- Abbreviations common
- Emojis frequent
- Short, conversational

**Negative Indicators (weaker weight):**
- Casual language ≠ negative
- Lowercase ≠ lack of respect
- Short messages ≠ dismissive

**Adjustment Formula:**
```python
def adjust_whatsapp_sentiment(base_score: float, text: str) -> float:
    score = base_score + 0.05  # Casual baseline adjustment

    # ALL CAPS less severe in chat
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    if caps_ratio > 0.7:
        score -= 0.05  # Weaker penalty than email

    # Emoji boost (positive emojis common in WhatsApp)
    positive_emojis = ['😊', '👍', '❤️', '🎉', '✨', '🙏']
    for emoji in positive_emojis:
        if emoji in text:
            score += 0.05
            break

    # Negative emojis
    negative_emojis = ['😠', '😡', '😤', '💔']
    for emoji in negative_emojis:
        if emoji in text:
            score -= 0.10
            break

    return max(0.0, min(1.0, score))
```

**Example:**
```
Input: "hey can u help me with this"
Base score: 0.50 (neutral)
Casual adjustment: +0.05
Final score: 0.55 (neutral) ✓ Correct (not negative despite informal tone)
```

---

### Web Form Channel

**Baseline:** No adjustment (semi-formal standard)

**Characteristics:**
- Structured input (name, email, subject, message)
- Semi-formal tone
- Clear problem description
- Medium length

**Negative Indicators (standard weight):**
- Similar to email but slightly more lenient
- Users may be frustrated but trying to be polite

**Adjustment Formula:**
```python
def adjust_webform_sentiment(base_score: float, text: str) -> float:
    score = base_score

    # Moderate ALL CAPS penalty
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    if caps_ratio > 0.7:
        score -= 0.10  # Between email and WhatsApp

    # Excessive punctuation
    if text.count('!') >= 3:
        score -= 0.08

    return max(0.0, min(1.0, score))
```

---

## Contextual Adjustments

### Message Length Impact

```python
def adjust_for_length(score: float, word_count: int) -> tuple[float, float]:
    """
    Adjust confidence based on message length.

    Short messages: Lower confidence (less context)
    Long messages: Higher confidence (more context)
    """
    if word_count < 5:
        confidence_penalty = 0.15
    elif word_count < 10:
        confidence_penalty = 0.10
    elif word_count > 100:
        confidence_boost = 0.05
    else:
        confidence_penalty = 0.0
        confidence_boost = 0.0

    return score, confidence_penalty if word_count < 10 else -confidence_boost
```

### Conversation History Impact

```python
def adjust_for_history(
    current_score: float,
    previous_scores: list[float]
) -> tuple[float, float]:
    """
    Adjust based on sentiment trend.

    Improving sentiment: Boost confidence
    Declining sentiment: Flag for attention
    """
    if not previous_scores:
        return current_score, 0.0

    avg_previous = sum(previous_scores) / len(previous_scores)

    # Sentiment improving
    if current_score > avg_previous + 0.2:
        confidence_boost = 0.10
    # Sentiment declining
    elif current_score < avg_previous - 0.2:
        confidence_boost = 0.05  # Less certain about sudden change
    else:
        confidence_boost = 0.0

    return current_score, confidence_boost
```

---

## Cross-Channel Patterns

### Universal Negative Indicators

These apply regardless of channel:

```python
UNIVERSAL_NEGATIVE = [
    # Profanity (strong negative)
    "fuck", "shit", "damn", "crap",

    # Threats (immediate escalation)
    "lawyer", "sue", "legal action", "attorney",

    # Extreme dissatisfaction
    "terrible", "horrible", "awful", "worst",
    "useless", "worthless", "garbage", "trash",

    # Frustration
    "broken", "not working", "doesn't work",
    "still not fixed", "again", "still",
]
```

### Universal Positive Indicators

```python
UNIVERSAL_POSITIVE = [
    # Gratitude
    "thank", "thanks", "appreciate", "grateful",

    # Satisfaction
    "great", "excellent", "perfect", "amazing",
    "wonderful", "fantastic", "awesome",

    # Resolution
    "solved", "fixed", "working now", "resolved",
]
```

---

## Escalation Threshold by Channel

| Channel | Base Threshold | Adjusted Threshold | Rationale |
|---------|----------------|-------------------|-----------|
| Email | 0.30 | 0.30 | Formal complaints are serious |
| WhatsApp | 0.30 | 0.25 | Casual tone may mask frustration |
| Web Form | 0.30 | 0.30 | Standard threshold |

**Note:** WhatsApp has a lower threshold because casual language may hide genuine frustration.

---

## Testing Channel Adjustments

### Email Test Cases

```python
test_cases_email = [
    {
        "text": "THIS IS UNACCEPTABLE",
        "expected_score": 0.0,  # Very negative
        "expected_escalate": True
    },
    {
        "text": "I am writing to express my dissatisfaction with your service.",
        "expected_score": 0.25,  # Negative
        "expected_escalate": True
    },
    {
        "text": "Thank you for your prompt assistance.",
        "expected_score": 0.85,  # Positive
        "expected_escalate": False
    }
]
```

### WhatsApp Test Cases

```python
test_cases_whatsapp = [
    {
        "text": "hey can u help me",
        "expected_score": 0.55,  # Neutral (casual adjusted)
        "expected_escalate": False
    },
    {
        "text": "this is so frustrating 😤",
        "expected_score": 0.20,  # Negative
        "expected_escalate": True
    },
    {
        "text": "thanks! 😊",
        "expected_score": 0.90,  # Very positive
        "expected_escalate": False
    }
]
```

### Web Form Test Cases

```python
test_cases_webform = [
    {
        "text": "I need help with the API integration.",
        "expected_score": 0.50,  # Neutral
        "expected_escalate": False
    },
    {
        "text": "Your product is completely broken!!!",
        "expected_score": 0.10,  # Very negative
        "expected_escalate": True
    }
]
```

---

## Implementation Example

```python
from enum import Enum

class Channel(str, Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    WEB_FORM = "web_form"

def apply_channel_adjustment(
    base_score: float,
    text: str,
    channel: Channel
) -> float:
    """Apply channel-specific sentiment adjustments."""

    if channel == Channel.EMAIL:
        return adjust_email_sentiment(base_score, text)
    elif channel == Channel.WHATSAPP:
        return adjust_whatsapp_sentiment(base_score, text)
    elif channel == Channel.WEB_FORM:
        return adjust_webform_sentiment(base_score, text)
    else:
        return base_score  # No adjustment for unknown channel
```

---

## Calibration Guidelines

### When to Recalibrate

- False positive rate >10% on any channel
- False negative rate >5% on any channel
- User feedback indicates incorrect escalations
- New channel added

### Calibration Process

1. Collect 100+ labeled messages per channel
2. Run sentiment analysis without adjustments
3. Calculate accuracy, false positive/negative rates
4. Adjust channel-specific thresholds
5. Re-test and validate
6. Deploy updated adjustments

---

## References

- Customer support best practices: Formal vs informal communication
- Sentiment analysis in social media: Handling casual language
- Cross-cultural communication: Channel preferences by region
