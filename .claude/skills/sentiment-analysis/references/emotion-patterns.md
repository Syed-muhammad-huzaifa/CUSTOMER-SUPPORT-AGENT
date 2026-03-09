# Emotion Detection Patterns

Comprehensive keyword and pattern-based emotion detection for customer support messages.

---

## Emotion Categories

### Primary Emotions (6 categories)

1. **Anger** - Strong negative emotion, immediate escalation
2. **Frustration** - Moderate negative emotion, potential escalation
3. **Satisfaction** - Positive emotion, problem resolved
4. **Gratitude** - Positive emotion, appreciative
5. **Confusion** - Neutral emotion, needs clarification
6. **Urgency** - Neutral/negative emotion, time-sensitive

---

## Anger Detection

**Severity:** High (immediate escalation recommended)

### Keywords

```python
ANGER_KEYWORDS = [
    # Profanity (strong indicators)
    "fuck", "fucking", "shit", "damn", "crap",
    "bullshit", "wtf", "hell",

    # Extreme dissatisfaction
    "terrible", "horrible", "awful", "worst",
    "useless", "worthless", "pathetic", "garbage",
    "trash", "joke", "ridiculous",

    # Threats
    "lawyer", "sue", "legal action", "attorney",
    "cancel", "refund", "money back",
    "unacceptable", "disgrace", "outrageous",
]
```

### Patterns

```python
ANGER_PATTERNS = [
    r"\bthis is (terrible|awful|unacceptable|ridiculous)\b",
    r"\byour (product|service|support) is (broken|useless|terrible)\b",
    r"\bI (demand|want|expect) (a refund|my money back)\b",
    r"\bI will (sue|contact|call) (my lawyer|an attorney)\b",
    r"\bcompletely (broken|useless|unacceptable)\b",
]
```

### Contextual Indicators

- ALL CAPS (>70% of message)
- Multiple exclamation marks (3+)
- Repeated words ("NOT NOT NOT")
- Negative emojis: 😠, 😡, 😤, 🤬

### Example Detection

```python
def detect_anger(text: str) -> tuple[bool, float]:
    """
    Detect anger in text.

    Returns:
        (is_angry, confidence)
    """
    text_lower = text.lower()

    # Count keyword matches
    keyword_matches = sum(1 for kw in ANGER_KEYWORDS if kw in text_lower)

    # Check patterns
    pattern_matches = sum(1 for p in ANGER_PATTERNS if re.search(p, text_lower))

    # Check ALL CAPS
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    all_caps = caps_ratio > 0.7

    # Check excessive punctuation
    excessive_punct = text.count('!') >= 3

    # Calculate confidence
    indicators = keyword_matches + pattern_matches + all_caps + excessive_punct
    confidence = min(indicators * 0.25, 1.0)

    is_angry = indicators >= 2

    return is_angry, confidence
```

---

## Frustration Detection

**Severity:** Medium (monitor, may escalate)

### Keywords

```python
FRUSTRATION_KEYWORDS = [
    # Repeated issues
    "again", "still", "yet", "another",
    "keep", "keeps", "always", "every time",

    # Not working
    "broken", "not working", "doesn't work",
    "won't work", "can't", "unable",

    # Time wasted
    "hours", "days", "weeks", "waiting",
    "tried everything", "nothing works",

    # Disappointment
    "disappointed", "frustrated", "annoyed",
    "irritated", "fed up", "tired of",
]
```

### Patterns

```python
FRUSTRATION_PATTERNS = [
    r"\bstill (not working|broken|having issues)\b",
    r"\bI('ve| have) tried (everything|multiple times)\b",
    r"\bthis (keeps|always) (happening|breaking)\b",
    r"\bwhy (is|does) (this|it) (still|not)\b",
    r"\bI('ve| have) been (waiting|trying) for (hours|days|weeks)\b",
]
```

### Example Detection

```python
def detect_frustration(text: str) -> tuple[bool, float]:
    """Detect frustration in text."""
    text_lower = text.lower()

    keyword_matches = sum(1 for kw in FRUSTRATION_KEYWORDS if kw in text_lower)
    pattern_matches = sum(1 for p in FRUSTRATION_PATTERNS if re.search(p, text_lower))

    # Repeated punctuation (less severe than anger)
    repeated_punct = text.count('!') >= 2 or text.count('?') >= 3

    indicators = keyword_matches + pattern_matches + repeated_punct
    confidence = min(indicators * 0.3, 1.0)

    is_frustrated = indicators >= 2

    return is_frustrated, confidence
```

---

## Satisfaction Detection

**Severity:** Positive (good customer experience)

### Keywords

```python
SATISFACTION_KEYWORDS = [
    # Resolution
    "solved", "fixed", "working", "resolved",
    "works now", "working now", "all set",

    # Quality
    "great", "excellent", "perfect", "amazing",
    "wonderful", "fantastic", "awesome", "brilliant",

    # Positive feedback
    "love", "impressed", "happy", "pleased",
    "satisfied", "exactly what", "just what",
]
```

### Patterns

```python
SATISFACTION_PATTERNS = [
    r"\b(problem|issue) (is )?(solved|fixed|resolved)\b",
    r"\b(it|this|that)('s| is) (working|fixed) now\b",
    r"\b(great|excellent|perfect) (solution|help|support)\b",
    r"\bexactly what I (needed|wanted)\b",
]
```

### Positive Emojis

```python
POSITIVE_EMOJIS = ['😊', '😃', '😄', '👍', '❤️', '🎉', '✨', '🙏', '💯', '✅']
```

---

## Gratitude Detection

**Severity:** Positive (appreciative customer)

### Keywords

```python
GRATITUDE_KEYWORDS = [
    # Thanks
    "thank", "thanks", "thank you", "thx", "ty",

    # Appreciation
    "appreciate", "appreciated", "grateful",
    "gratitude", "thankful",

    # Helpfulness
    "helpful", "helped", "help", "assist",
    "support", "quick", "fast", "prompt",
]
```

### Patterns

```python
GRATITUDE_PATTERNS = [
    r"\bthank(s| you)\b",
    r"\bI appreciate (your|the|this)\b",
    r"\b(very|really|so) helpful\b",
    r"\bthanks for (the|your) (help|support|quick response)\b",
]
```

---

## Confusion Detection

**Severity:** Neutral (needs clarification)

### Keywords

```python
CONFUSION_KEYWORDS = [
    # Questions
    "how", "what", "where", "when", "why", "which",

    # Uncertainty
    "confused", "unclear", "don't understand",
    "not sure", "unsure", "uncertain",

    # Clarification
    "mean", "means", "explain", "clarify",
]
```

### Patterns

```python
CONFUSION_PATTERNS = [
    r"\bhow (do|can|does) (I|you)\b",
    r"\bwhat (is|does|do)\b",
    r"\bI('m| am) (confused|not sure|unclear)\b",
    r"\bcan you (explain|clarify)\b",
]
```

---

## Urgency Detection

**Severity:** Time-sensitive (prioritize response)

### Keywords

```python
URGENCY_KEYWORDS = [
    # Time pressure
    "urgent", "asap", "immediately", "right now",
    "emergency", "critical", "important",

    # Deadlines
    "deadline", "today", "tonight", "tomorrow",
    "soon", "quickly", "fast",

    # Impact
    "down", "outage", "not working", "broken",
    "production", "live", "customers affected",
]
```

### Patterns

```python
URGENCY_PATTERNS = [
    r"\bneed (this|help|support) (asap|urgently|immediately)\b",
    r"\b(urgent|critical|emergency) (issue|problem)\b",
    r"\b(production|live|site) is down\b",
    r"\bdeadline (is|in|today|tomorrow)\b",
]
```

---

## Multi-Emotion Detection

Messages can contain multiple emotions:

```python
def detect_all_emotions(text: str) -> dict:
    """
    Detect all emotions in text.

    Returns:
        {
            "anger": (bool, confidence),
            "frustration": (bool, confidence),
            "satisfaction": (bool, confidence),
            "gratitude": (bool, confidence),
            "confusion": (bool, confidence),
            "urgency": (bool, confidence)
        }
    """
    return {
        "anger": detect_anger(text),
        "frustration": detect_frustration(text),
        "satisfaction": detect_satisfaction(text),
        "gratitude": detect_gratitude(text),
        "confusion": detect_confusion(text),
        "urgency": detect_urgency(text),
    }
```

---

## Emotion Priority

When multiple emotions detected, prioritize by severity:

1. **Anger** (highest priority - immediate escalation)
2. **Urgency** (high priority - fast response needed)
3. **Frustration** (medium priority - monitor)
4. **Confusion** (medium priority - clarification needed)
5. **Satisfaction** (positive - track for metrics)
6. **Gratitude** (positive - track for metrics)

---

## Sentiment Score Impact

Emotions affect the final sentiment score:

```python
def adjust_sentiment_for_emotions(
    base_score: float,
    emotions: dict
) -> float:
    """Adjust sentiment score based on detected emotions."""

    score = base_score

    # Negative emotions
    if emotions["anger"][0]:
        score -= 0.20 * emotions["anger"][1]
    if emotions["frustration"][0]:
        score -= 0.10 * emotions["frustration"][1]

    # Positive emotions
    if emotions["satisfaction"][0]:
        score += 0.15 * emotions["satisfaction"][1]
    if emotions["gratitude"][0]:
        score += 0.10 * emotions["gratitude"][1]

    # Neutral emotions (no score change)
    # confusion, urgency don't affect sentiment

    return max(0.0, min(1.0, score))
```

---

## Testing Emotion Detection

```python
test_cases = [
    {
        "text": "THIS IS COMPLETELY UNACCEPTABLE!!!",
        "expected_emotions": ["anger"],
        "expected_score": 0.0
    },
    {
        "text": "I've tried everything and it still doesn't work",
        "expected_emotions": ["frustration"],
        "expected_score": 0.25
    },
    {
        "text": "Thanks for the quick help! Problem solved.",
        "expected_emotions": ["gratitude", "satisfaction"],
        "expected_score": 0.90
    },
    {
        "text": "How do I create a recurring task?",
        "expected_emotions": ["confusion"],
        "expected_score": 0.50
    },
    {
        "text": "URGENT: Production site is down, need help ASAP",
        "expected_emotions": ["urgency"],
        "expected_score": 0.40
    }
]
```

---

## Edge Cases

### Mixed Emotions

```
"I'm frustrated but appreciate your help"
→ Emotions: frustration + gratitude
→ Score: 0.45 (slightly below neutral)
```

### Sarcasm (Known Limitation)

```
"Oh great, another bug. Just what I needed."
→ Detected: satisfaction (incorrect)
→ Actual: frustration/anger
→ Mitigation: Context from conversation history
```

### Cultural Differences

- Some cultures use more direct language
- Others are more indirect even when frustrated
- Adjust thresholds based on customer demographics

---

## References

- Emotion detection in text: NLP techniques
- Customer support sentiment analysis best practices
- Plutchik's wheel of emotions
- Ekman's basic emotions theory
