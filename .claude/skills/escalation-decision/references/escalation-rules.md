# Escalation Keywords Reference

Comprehensive keyword patterns for detecting queries that must be escalated to human support.

**Source**: escalation-rules.md + company-profile.md (Out-of-Scope Topics)

## Detection Strategy

1. **Pre-process query**: lowercase, remove punctuation, tokenize
2. **Check each category**: match keywords or phrases
3. **Return immediately** on first match (don't search documentation)
4. **Log detection**: keyword matched, category, original query

---

## Official Escalation Categories (13 Total)

From escalation-rules.md (10 categories) + company-profile.md (1 additional)

---

## Category 1: Pricing & Billing

**Reason Code**: `pricing_or_billing`

### Keywords (exact match)
```
price, prices, pricing, cost, costs, costing
plan, plans, tier, tiers
upgrade, downgrade, upgrading, downgrading
discount, discounts, coupon, coupons
trial, trials, free trial
billing, bill, invoice, invoices, invoicing
payment, payments, charge, charges, charged
subscription, subscriptions
quote, quotes, quotation
```

### Phrases (substring match)
```
"how much"
"what does it cost"
"price for"
"cost of"
"pricing for"
"upgrade to"
"downgrade to"
"annual cost"
"monthly cost"
"per user"
"per seat"
```

### Examples
- ✅ "Pricing for Business plan – 120 users" → ESCALATE
- ✅ "How much does the enterprise plan cost?" → ESCALATE
- ✅ "Can I get a discount for annual billing?" → ESCALATE
- ❌ "How do I prioritize tasks?" → SEARCH (priority ≠ pricing)

---

## Category 2: Legal & Compliance

**Reason Code**: `legal_or_compliance`

### Keywords (exact match)
```
lawyer, lawyers, attorney, attorneys
legal, sue, suing, lawsuit
contract, contracts, agreement, agreements
MSA, SLA, DPA, GDPR, CCPA, HIPAA, SOC2
compliance, compliant, regulation, regulations
privacy, privacy policy
terms, terms of service, TOS
subpoena, court order
audit, auditing
```

### Phrases (substring match)
```
"legal team"
"our lawyer"
"data processing agreement"
"service level agreement"
"master service agreement"
"right to be forgotten"
"data deletion"
"GDPR request"
"compliance requirements"
"regulatory"
```

### Examples
- ✅ "Request for signed Data Processing Agreement" → ESCALATE
- ✅ "GDPR data deletion request" → ESCALATE
- ✅ "Our legal team needs to review your MSA" → ESCALATE
- ❌ "How do I delete an issue?" → SEARCH (delete issue ≠ data deletion)

---

## Category 3: Refunds & Cancellations

**Reason Code**: `refund_or_cancellation`

### Keywords (exact match)
```
refund, refunds, refunding, refunded
reimburse, reimbursement
chargeback, chargebacks
cancel, cancellation, cancelling, cancelled
money back
return payment
```

### Phrases (substring match)
```
"want a refund"
"request refund"
"cancel subscription"
"cancel my account"
"money back"
"get my money back"
"return my payment"
```

### Examples
- ✅ "I want full refund for last 2 months" → ESCALATE
- ✅ "Refund request – last invoice" → ESCALATE
- ✅ "Cancel my subscription immediately" → ESCALATE
- ❌ "How do I cancel a task?" → SEARCH (cancel task ≠ cancel subscription)

---

## Category 4: Future Features & Roadmap

**Reason Code**: `future_feature_or_roadmap`

### Keywords (exact match)
```
roadmap, timeline, ETA, when
upcoming, future, planned, planning
soon, eventually
```

### Phrases (substring match)
```
"when will"
"when are you"
"do you plan"
"will you add"
"are you planning"
"in the future"
"on the roadmap"
"coming soon"
"next release"
"future version"
```

### Examples
- ✅ "When will you add native OKR tracking?" → ESCALATE
- ✅ "Do you plan to support X in the future?" → ESCALATE
- ✅ "What's on your roadmap?" → ESCALATE
- ❌ "When I create a task, where does it go?" → SEARCH (when = conditional, not timeline)

---

## Category 5: Self-Hosted & On-Premise

**Reason Code**: `self_hosted_or_onpremise`

### Keywords (exact match)
```
self-hosted, self hosted, selfhosted
on-premise, on premise, onpremise, on-prem
docker, kubernetes, k8s, helm
deployment, deploy, deploying
private cloud, private server
```

### Phrases (substring match)
```
"self host"
"host ourselves"
"our own servers"
"private deployment"
"on our infrastructure"
"docker image"
"helm chart"
```

### Examples
- ✅ "Do you offer an on-premise version?" → ESCALATE
- ✅ "Can we self-host FlowForge?" → ESCALATE
- ✅ "Do you provide Docker images?" → ESCALATE
- ❌ "How do I deploy an issue to production?" → SEARCH (deploy issue ≠ deploy software)

---

## Category 6: Explicit Human Request

**Reason Code**: `explicit_human_request`

### Keywords (exact match)
```
human, humans, person, people
agent, agents, representative, rep
live, real, actual
someone, somebody
```

### Phrases (substring match)
```
"talk to human"
"speak to human"
"real person"
"live agent"
"human support"
"not a bot"
"actual person"
"get me a human"
"connect me to"
"transfer me"
```

### Examples
- ✅ "human please – this is taking too long" → ESCALATE
- ✅ "Can I talk to a real person?" → ESCALATE
- ✅ "I need to speak with someone" → ESCALATE

---

## Category 7: Security Vulnerability Reports

**Reason Code**: `security_report`

### Keywords (exact match)
```
vulnerability, vulnerabilities
security, exploit, exploited
breach, breached, xss, injection
sql injection, credentials, leak, leaked
suspicious activity, hacked, hack
```

### Phrases (substring match)
```
"security vulnerability"
"security issue"
"potential exploit"
"breach suspicion"
"credentials leak"
"found a bug that"
"security flaw"
```

### Examples
- ✅ "We discovered a potential XSS vulnerability" → ESCALATE
- ✅ "Security vulnerability report" → ESCALATE
- ✅ "Found a security issue in the comment field" → ESCALATE
- ❌ "How do I reset my password?" → SEARCH (password reset ≠ security incident)

---

## Category 8: Abusive Language

**Reason Code**: `explicit_human_request`

### Keywords (exact match)
```
human, humans, person, people
agent, agents, representative, rep
live, real, actual
someone, somebody
```

### Phrases (substring match)
```
"talk to human"
"speak to human"
"real person"
"live agent"
"human support"
"not a bot"
"actual person"
"get me a human"
"connect me to"
"transfer me"
```

### Examples
- ✅ "human please – this is taking too long" → ESCALATE
- ✅ "Can I talk to a real person?" → ESCALATE
- ✅ "I need to speak with someone" → ESCALATE

---

## Category 7: Abusive Language

**Reason Code**: `abusive_language`

### Detection Method
- Profanity filter (use external library like `better-profanity`)
- ALL CAPS detection (>70% of message)
- Repeated punctuation (!!!, ???)
- Threatening language

### Keywords (exact match)
```
garbage, trash, crap, shit, fuck, damn
terrible, horrible, awful, worst
useless, worthless, pathetic
```

### Phrases (substring match)
```
"THIS IS UNACCEPTABLE"
"YOUR PRODUCT IS BROKEN"
"COMPLETE TRASH"
"FIX IT NOW"
```

### Examples
- ✅ "this app is absolute garbage!!!" → ESCALATE
- ✅ "YOUR SUPPORT IS TERRIBLE" → ESCALATE
- ✅ "THIS IS UNACCEPTABLE – YOUR PRODUCT IS BROKEN" → ESCALATE

---

## Implementation Pattern

```python
import re
from typing import Optional, Tuple

ESCALATION_PATTERNS = {
    "pricing_or_billing": {
        "keywords": ["price", "pricing", "cost", "plan", "upgrade", "discount", "trial", "billing", "invoice", "payment", "subscription", "quote"],
        "phrases": ["how much", "what does it cost", "price for", "cost of", "per user", "per seat"]
    },
    "legal_or_compliance": {
        "keywords": ["lawyer", "legal", "sue", "contract", "MSA", "SLA", "DPA", "GDPR", "CCPA", "compliance", "privacy", "subpoena"],
        "phrases": ["legal team", "data processing agreement", "right to be forgotten", "data deletion"]
    },
    "refund_or_cancellation": {
        "keywords": ["refund", "reimburse", "chargeback", "cancel", "cancellation"],
        "phrases": ["want a refund", "money back", "cancel subscription"]
    },
    "future_feature_or_roadmap": {
        "keywords": ["roadmap", "timeline", "ETA", "upcoming", "future", "planned", "soon"],
        "phrases": ["when will", "do you plan", "will you add", "on the roadmap"]
    },
    "self_hosted_or_onpremise": {
        "keywords": ["self-hosted", "on-premise", "docker", "kubernetes", "helm"],
        "phrases": ["self host", "our own servers", "private deployment"]
    },
    "explicit_human_request": {
        "keywords": ["human", "person", "agent", "representative", "live", "real"],
        "phrases": ["talk to human", "real person", "live agent", "not a bot"]
    }
}

def detect_escalation(query: str) -> Tuple[bool, Optional[str], list]:
    """
    Detect if query requires escalation.

    Returns:
        (should_escalate, reason_code, detected_keywords)
    """
    query_lower = query.lower()
    query_normalized = re.sub(r'[^\w\s]', ' ', query_lower)

    for reason_code, patterns in ESCALATION_PATTERNS.items():
        # Check keywords
        for keyword in patterns["keywords"]:
            if re.search(r'\b' + re.escape(keyword) + r'\b', query_normalized):
                return (True, reason_code, [keyword])

        # Check phrases
        for phrase in patterns["phrases"]:
            if phrase in query_lower:
                return (True, reason_code, [phrase])

    # Check abusive language
    if query.isupper() and len(query) > 20:
        return (True, "abusive_language", ["ALL CAPS"])

    if query.count("!") >= 3 or query.count("?") >= 3:
        return (True, "high_negative_sentiment", ["excessive punctuation"])

    return (False, None, [])
```

---

## Edge Cases & Disambiguation

### False Positives to Avoid

| Query | Might Match | Correct Handling |
|-------|-------------|------------------|
| "How do I prioritize tasks?" | "price" in prioritize | ❌ Don't escalate - use word boundaries |
| "When I create a task..." | "when" keyword | ❌ Don't escalate - conditional, not timeline |
| "Cancel a task" | "cancel" keyword | ❌ Don't escalate - task action, not subscription |
| "Delete an issue" | "delete" keyword | ❌ Don't escalate - feature action, not data deletion |

### Solution: Context-Aware Matching

```python
# Use word boundaries for keywords
r'\bprice\b'  # Matches "price" but not "prioritize"

# Check surrounding context for phrases
if "when will" in query and ("add" in query or "support" in query):
    # Likely asking about future features
    escalate = True
elif "when" in query and ("create" in query or "do" in query):
    # Likely asking about workflow
    escalate = False
```

---

## Testing Checklist

- [ ] All 51 sample tickets classified correctly
- [ ] Zero false positives on legitimate product questions
- [ ] 100% detection on pricing/legal/refund queries
- [ ] Handles mixed-case and punctuation variations
- [ ] Word boundary matching prevents substring false positives
- [ ] Phrase matching handles natural language variations
