# Sentiment Analysis Models Reference

Comprehensive guide to sentiment analysis models for customer support messages.

---

## Model Selection Strategy

### Primary: Transformer-Based Models

**Recommended: DistilBERT SST-2**
- Model: `distilbert-base-uncased-finetuned-sst-2-english`
- Size: 268 MB
- Inference time: 50-200ms (CPU), 10-30ms (GPU)
- Accuracy: ~91% on SST-2 benchmark
- Best for: Formal text, email, web forms

**Installation:**
```python
from transformers import pipeline

sentiment_pipeline = pipeline(
    "sentiment-analysis",
    model="distilbert-base-uncased-finetuned-sst-2-english",
    device=0  # GPU, use -1 for CPU
)
```

**Usage:**
```python
result = sentiment_pipeline("I'm very frustrated with this issue")
# Output: [{'label': 'NEGATIVE', 'score': 0.9998}]
```

**Advantages:**
- High accuracy on complex sentences
- Understands context and negation
- Pre-trained on Stanford Sentiment Treebank
- Fast inference with distillation

**Limitations:**
- Requires ~300MB memory
- Slower than rule-based (50-200ms)
- May struggle with very short text
- Not optimized for chat/informal language

---

### Fallback: VADER Sentiment Analyzer

**Model: VADER (Valence Aware Dictionary and sEntiment Reasoner)**
- Library: `vaderSentiment`
- Size: <1 MB
- Inference time: 1-5ms
- Accuracy: ~80% on social media text
- Best for: Short messages, WhatsApp, informal text

**Installation:**
```python
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

analyzer = SentimentIntensityAnalyzer()
```

**Usage:**
```python
scores = analyzer.polarity_scores("I'm very frustrated with this issue")
# Output: {'neg': 0.508, 'neu': 0.492, 'pos': 0.0, 'compound': -0.5719}
```

**Advantages:**
- Extremely fast (<5ms)
- No model loading required
- Handles emojis, slang, capitalization
- Good for short, informal text
- Low memory footprint

**Limitations:**
- Lower accuracy on complex sentences
- Rule-based, not context-aware
- May miss subtle sentiment
- Not fine-tuned for customer support

---

## Hybrid Approach (Recommended)

Use both models strategically:

```python
async def analyze_sentiment(message_text: str, channel: str):
    # Short messages or WhatsApp → VADER
    if len(message_text.split()) < 10 or channel == "whatsapp":
        return vader_analysis(message_text)

    # Longer messages or email → Transformer
    try:
        return transformer_analysis(message_text)
    except Exception:
        # Fallback to VADER on error
        return vader_analysis(message_text)
```

---

## Score Normalization

### DistilBERT SST-2 → 0-1 Scale

```python
def normalize_transformer_score(label: str, score: float) -> float:
    """
    Convert transformer output to 0-1 scale.

    Input:
        label: "POSITIVE" or "NEGATIVE"
        score: confidence (0-1)

    Output:
        sentiment_score: 0 (very negative) to 1 (very positive)
    """
    if label == "POSITIVE":
        # Map 0.5-1.0 confidence to 0.5-1.0 sentiment
        return 0.5 + (score - 0.5)
    else:  # NEGATIVE
        # Map 0.5-1.0 confidence to 0.5-0.0 sentiment
        return 0.5 - (score - 0.5)
```

### VADER → 0-1 Scale

```python
def normalize_vader_score(compound: float) -> float:
    """
    Convert VADER compound score to 0-1 scale.

    Input:
        compound: -1 (very negative) to +1 (very positive)

    Output:
        sentiment_score: 0 (very negative) to 1 (very positive)
    """
    # Linear transformation: [-1, 1] → [0, 1]
    return (compound + 1) / 2
```

---

## Confidence Calculation

### Transformer Confidence

```python
def calculate_transformer_confidence(score: float) -> float:
    """
    Transformer score IS the confidence.

    DistilBERT returns softmax probability, which represents
    model confidence in the predicted label.
    """
    return score
```

### VADER Confidence

```python
def calculate_vader_confidence(scores: dict) -> float:
    """
    Estimate confidence from VADER scores.

    Higher absolute compound = higher confidence.
    Mixed pos/neg = lower confidence.
    """
    compound = abs(scores['compound'])

    # Penalize mixed sentiment
    pos_neg_ratio = min(scores['pos'], scores['neg']) / max(scores['pos'], scores['neg'], 0.01)
    mixed_penalty = pos_neg_ratio * 0.2

    confidence = compound - mixed_penalty
    return max(0.0, min(1.0, confidence))
```

---

## Model Caching for Performance

### Cache Transformer Model

```python
import os
from transformers import pipeline

# Set cache directory
os.environ['TRANSFORMERS_CACHE'] = '/app/models/cache'

# Load model once at startup
_sentiment_pipeline = None

def get_sentiment_pipeline():
    global _sentiment_pipeline
    if _sentiment_pipeline is None:
        _sentiment_pipeline = pipeline(
            "sentiment-analysis",
            model="distilbert-base-uncased-finetuned-sst-2-english",
            device=0  # GPU
        )
    return _sentiment_pipeline
```

### Pre-download Models

```bash
# Download model during Docker build
python -c "from transformers import pipeline; pipeline('sentiment-analysis', model='distilbert-base-uncased-finetuned-sst-2-english')"
```

---

## Alternative Models

### For Multilingual Support

**Model: `nlptown/bert-base-multilingual-uncased-sentiment`**
- Supports: English, Dutch, German, French, Spanish, Italian
- Output: 1-5 star rating
- Use case: International customer base

### For Emotion Detection

**Model: `j-hartmann/emotion-english-distilroberta-base`**
- Detects: anger, disgust, fear, joy, neutral, sadness, surprise
- More granular than positive/negative
- Use case: Detailed emotion tracking

### For Social Media / Informal Text

**Model: `cardiffnlp/twitter-roberta-base-sentiment`**
- Fine-tuned on Twitter data
- Better for casual, short messages
- Use case: WhatsApp, chat-style messages

---

## Performance Optimization

### GPU Acceleration

```python
import torch

# Check GPU availability
device = 0 if torch.cuda.is_available() else -1

sentiment_pipeline = pipeline(
    "sentiment-analysis",
    model="distilbert-base-uncased-finetuned-sst-2-english",
    device=device
)
```

### Batch Processing

```python
# Process multiple messages at once
messages = ["Message 1", "Message 2", "Message 3"]
results = sentiment_pipeline(messages, batch_size=8)
```

### Model Quantization

```python
# Reduce model size and increase speed
from transformers import AutoModelForSequenceClassification, AutoTokenizer
import torch

model = AutoModelForSequenceClassification.from_pretrained(
    "distilbert-base-uncased-finetuned-sst-2-english"
)
model = torch.quantization.quantize_dynamic(
    model, {torch.nn.Linear}, dtype=torch.qint8
)
```

---

## Testing and Validation

### Benchmark on Customer Support Data

```python
# Test on labeled customer messages
test_cases = [
    ("THIS IS UNACCEPTABLE", "negative"),
    ("Thanks for the help!", "positive"),
    ("How do I create a task?", "neutral"),
]

correct = 0
for message, expected in test_cases:
    result = analyze_sentiment(message)
    predicted = result["sentiment_label"]
    if predicted == expected:
        correct += 1

accuracy = correct / len(test_cases)
print(f"Accuracy: {accuracy:.2%}")
```

---

## Error Handling

```python
async def safe_transformer_analysis(text: str):
    try:
        result = sentiment_pipeline(text[:512])  # Truncate to max length
        return result[0]
    except Exception as e:
        logger.error(f"Transformer analysis failed: {e}")
        # Fallback to VADER
        return vader_analysis(text)
```

---

## References

- DistilBERT Paper: https://arxiv.org/abs/1910.01108
- VADER Paper: https://ojs.aaai.org/index.php/ICWSM/article/view/14550
- Hugging Face Transformers: https://huggingface.co/docs/transformers
- SST-2 Dataset: https://nlp.stanford.edu/sentiment/
