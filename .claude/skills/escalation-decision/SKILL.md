---
name: escalation-decision
description: Makes final escalation decisions based on conversation context, sentiment trends, and keyword detection. This skill should be used after generating a response to determine if human intervention is needed.
---

# Escalation Decision Skill

Final escalation decision-making for customer support conversations based on **keyword detection**, **sentiment trends**, and **conversation context**.

## What This Skill Does

- Detects escalation keywords (pricing, legal, refunds, threats, explicit requests)
- Analyzes sentiment trends across conversation history
- Considers failed search attempts and unresolved issues
- Returns binary escalation decision with reason code
- Provides escalation context for human handoff

## What This Skill Does NOT Do

- Analyze individual message sentiment (use Sentiment Analysis Skill)
- Search knowledge base (use Knowledge Retrieval Skill)
- Format responses (use Channel Adaptation Skill)
- Execute the actual escalation (caller handles handoff)

---

## Before Implementation

Gather context to ensure successful implementation:

| Source | Gather |
|--------|--------|
| **Codebase** | Existing escalation logic, ticket system integration |
| **Conversation** | Escalation thresholds, reason codes, handoff procedures |
| **Skill References** | Escalation patterns from `references/escalation-rules.md` |
| **User Guidelines** | Project-specific escalation policies, SLAs |

Ensure all required context is gathered before implementing.
Only ask user for THEIR specific requirements (domain expertise is in this skill).

---

## Decision Workflow

### Step 1: Keyword Detection (Pre-emptive Escalation)

```
Input: customer message text
  ↓
Check for immediate escalation keywords
  - Pricing/billing: "price", "cost", "plan", "upgrade", "discount"
  - Legal: "lawyer", "sue", "legal", "attorney", "MSA", "DPA", "GDPR"
  - Refunds: "refund", "money back", "chargeback", "cancel subscription"
  - Threats: "lawyer", "sue", "legal action"
  - Explicit human request: "human", "person", "agent", "representative"
  ↓
If keyword detected → ESCALATE immediately
  - Return: should_escalate=true, reason=<reason_code>
  - Skip further analysis
```

**Reason Codes:**
- `pricing_or_billing`
- `legal_or_compliance`
- `refund_or_cancellation`
- `explicit_human_request`
- `security_report`
- `future_feature_or_roadmap`
- `self_hosted_or_onpremise`

### Step 2: Sentiment Trend Analysis

```
If no keyword escalation triggered
  ↓
Analyze sentiment trend from conversation history
  - Current sentiment score < 0.3? → Negative flag
  - Declining trend (3+ messages)? → Deteriorating flag
  - Consistently negative (all messages < 0.4)? → Persistent flag
  ↓
If negative + deteriorating → ESCALATE
  - Return: should_escalate=true, reason="high_negative_sentiment"
```

### Step 3: Failed Resolution Detection

```
If no escalation yet
  ↓
Check conversation context
  - Knowledge base returned 0 results (2+ times)? → No information flag
  - Same issue repeated (3+ messages)? → Unresolved flag
  - Customer explicitly states "not helpful"? → Dissatisfaction flag
  ↓
If no_information + unresolved → ESCALATE
  - Return: should_escalate=true, reason="no_information_found"
```

### Step 4: Final Decision

```
If no escalation triggered
  ↓
Return: should_escalate=false, reason=null
  - Continue with automated response
```

---

## Escalation Rules Reference

### Category 1: Pricing & Billing

**Keywords:** price, pricing, cost, plan, upgrade, downgrade, discount, trial, billing, invoice, payment, subscription, quote

**Phrases:** "how much", "what does it cost", "price for", "per user", "per seat"

**Reason Code:** `pricing_or_billing`

**Why Escalate:** Pricing discussions require sales team, custom quotes, or contract negotiations

---

### Category 2: Legal & Compliance

**Keywords:** lawyer, legal, sue, contract, MSA, SLA, DPA, GDPR, CCPA, HIPAA, compliance, privacy, subpoena

**Phrases:** "legal team", "data processing agreement", "right to be forgotten", "GDPR request"

**Reason Code:** `legal_or_compliance`

**Why Escalate:** Legal matters require legal team review, cannot be handled by support

---

### Category 3: Refunds & Cancellations

**Keywords:** refund, reimburse, chargeback, cancel, cancellation, money back

**Phrases:** "want a refund", "cancel subscription", "get my money back"

**Reason Code:** `refund_or_cancellation`

**Why Escalate:** Financial transactions require authorization, fraud prevention

---

### Category 4: Explicit Human Request

**Keywords:** human, person, agent, representative, live, real, someone

**Phrases:** "talk to human", "real person", "live agent", "not a bot"

**Reason Code:** `explicit_human_request`

**Why Escalate:** Customer explicitly requests human, respect their preference

---

### Category 5: High Negative Sentiment

**Trigger:** Sentiment score < 0.3 for current message OR declining trend over 3+ messages

**Reason Code:** `high_negative_sentiment`

**Why Escalate:** Frustrated customers need empathy and personalized attention

---

### Category 6: No Information Found

**Trigger:** Knowledge base returned 0 results on 2+ search attempts

**Reason Code:** `no_information_found`

**Why Escalate:** Question outside documentation scope, needs expert knowledge

---

### Category 7: Security Vulnerability

**Keywords:** vulnerability, security, exploit, breach, xss, injection, credentials leak

**Phrases:** "security vulnerability", "found a bug that", "security flaw"

**Reason Code:** `security_report`

**Why Escalate:** Security issues require immediate security team attention

---

## Implementation Pattern

```
Decision Logic:
1. Check keywords (immediate escalation)
2. If no keyword match → Check sentiment trend
3. If sentiment OK → Check failed resolution
4. If all checks pass → No escalation

Return Format:
{
  "should_escalate": true/false,
  "reason": "reason_code" or null,
  "detected_keywords": ["keyword1", "keyword2"],
  "sentiment_trend": "declining" or "stable" or "improving",
  "context": "Additional context for human agent"
}
```

---

## Testing Strategy

Use test cases from `assets/test-cases.json`:

```
Test Case 1: Pricing keyword
Input: "How much does the enterprise plan cost?"
Expected: should_escalate=true, reason="pricing_or_billing"

Test Case 2: Legal keyword
Input: "I need a signed DPA for GDPR compliance"
Expected: should_escalate=true, reason="legal_or_compliance"

Test Case 3: Negative sentiment trend
Input: Conversation with 3 messages, all sentiment < 0.3
Expected: should_escalate=true, reason="high_negative_sentiment"

Test Case 4: Failed searches
Input: 2 knowledge base searches returned 0 results
Expected: should_escalate=true, reason="no_information_found"

Test Case 5: Normal conversation
Input: "How do I create a task?" (sentiment=0.5, 1 search with results)
Expected: should_escalate=false, reason=null
```

---

## Edge Cases

### False Positives to Avoid

| Query | Might Match | Correct Handling |
|-------|-------------|------------------|
| "How do I prioritize tasks?" | "price" in prioritize | Use word boundaries: `\bprice\b` |
| "When I create a task..." | "when" keyword | Conditional context, not timeline question |
| "Cancel a task" | "cancel" keyword | Task action, not subscription cancellation |
| "Delete an issue" | "delete" keyword | Feature action, not data deletion request |

### Context-Aware Matching

```
Use word boundaries for keywords:
  \bprice\b matches "price" but not "prioritize"

Check surrounding context:
  "when will you add X" → escalate (future feature)
  "when I create a task" → don't escalate (workflow question)

Combine multiple signals:
  Single keyword + neutral sentiment → may not escalate
  Single keyword + negative sentiment → definitely escalate
```

---

## Integration Patterns

### As MCP Tool

```python
from mcp.server import Server

server = Server("customer-success-fte")

@server.tool("decide_escalation")
async def decide_escalation(
    message_text: str,
    sentiment_score: float,
    sentiment_history: list,
    search_attempts: int,
    search_results_count: int
) -> str:
    """Decide if conversation should be escalated to human."""
    # Implementation follows decision workflow above
    pass
```

### As OpenAI Agents SDK Function Tool

```python
from agents import function_tool
from pydantic import BaseModel, Field
from typing import List, Optional

class EscalationInput(BaseModel):
    message_text: str = Field(description="Customer message")
    sentiment_score: float = Field(description="Current sentiment score 0-1")
    sentiment_history: List[float] = Field(description="Previous sentiment scores")
    search_attempts: int = Field(description="Number of knowledge base searches")
    search_results_count: int = Field(description="Total results found")

class EscalationOutput(BaseModel):
    should_escalate: bool
    reason: Optional[str]
    detected_keywords: List[str]
    context: str

@function_tool
async def decide_escalation(input: EscalationInput) -> EscalationOutput:
    """Make final escalation decision based on conversation context."""
    # Implementation follows decision workflow above
    pass
```

---

## Performance Requirements

| Metric | Target | Measurement |
|--------|--------|-------------|
| Response time | <100ms | Decision latency |
| Accuracy | >95% | Correct escalation decisions |
| False positive rate | <5% | Unnecessary escalations |
| False negative rate | <2% | Missed escalations (critical) |

---

## Implementation Checklist

Before deploying, verify:

- [ ] All 13 escalation categories implemented
- [ ] Word boundary matching prevents false positives
- [ ] Sentiment trend analysis considers 3+ messages
- [ ] Failed search detection tracks attempts
- [ ] Reason codes match escalation-rules.md
- [ ] Context provided for human handoff
- [ ] Test suite passes with >95% accuracy
- [ ] False negative rate <2% (critical)
- [ ] Integration tested with MCP server and OpenAI SDK

---

## Reference Files

| File | Purpose |
|------|---------|
| `references/escalation-rules.md` | Complete escalation rules and keyword patterns |
| `assets/test-cases.json` | Test cases from sample customer tickets |

---

## Quick Start

When implementing escalation decisions:

1. **Check keywords first** using patterns from `references/escalation-rules.md`
2. **Analyze sentiment trend** if no keyword match
3. **Check failed resolution** if sentiment is acceptable
4. **Return decision** with reason code and context

**Critical**: False negatives (missed escalations) are more costly than false positives. When in doubt, escalate.
