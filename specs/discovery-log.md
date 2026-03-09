# Discovery Log — FlowForge Customer Success AI (Final, Single Markdown File)

**Date:** 2026-02-26  
**Project:** Multi-Channel Customer Success AI Agent  
**Channels:** Gmail (Email), WhatsApp, Web Form  
**Phase:** Hackathon Core Scope (Text-Only)  
**Objective:** 24/7 first-response + automated resolution where safe, with strict escalation guardrails.

---

## 0) Executive Summary

FlowForge needs a **24/7 AI Customer Success agent** that:
- Responds within seconds for automatable questions
- Enforces **hard escalation guardrails** (pricing, refunds, legal, security, roadmap, human request)
- Handles **multi-channel text conversations** consistently (Email, WhatsApp, Web Form)
- Maintains a unified **ticket + conversation record**
- Performs **safe identity resolution** across channels
- Operates entirely on **text input only** for the hackathon phase

**Core Principle:**  
> **Knowledge ≠ Permission**  
Even if the AI knows the answer, restricted topics must always escalate.

---

## 1) Data Reality Note (Sample vs Production)

> **Note:** The channel mix in the 51 sample tickets may not match live production traffic. Real production logs must be used to tune SLA, concurrency, and scaling after deployment.

---

## 2) Scope Definition

### 2.1 In Scope (Hackathon Phase)
- Text-only intake → normalize → classify → respond → log → escalate
- Knowledge-base answering from `product-docs.md` (English-only)
- Deterministic escalation with reason codes
- Identity resolution (safe linking)
- Channel-aware response formatting (Email / WhatsApp / Web Form)

### 2.2 Explicitly Out of Scope (Always Escalate)
- Pricing, plans, billing, discounts, trials, invoices
- Refunds, chargebacks, cancellations
- Legal/compliance (GDPR, DPA, SLA, contracts, CCPA)
- Security vulnerabilities or breaches
- Roadmap, ETAs, future features
- Competitor comparisons
- Account deletion or non-standard exports
- Any request requiring privileged account access

---

## 3) System Overview (Hackathon Architecture)

### 3.1 Ticket Category Classification (From 51 Sample Tickets)

Based on analysis of sample tickets, the agent must classify incoming messages into these categories:

#### Category 1: How-To / Product Questions (~33%, 17 tickets)
**Characteristics:**
- "How do I...?" or "Where can I find...?"
- Feature usage questions
- Configuration guidance
- Integration setup

**Agent Action:**
1. Search knowledge base (max 2 attempts)
2. Provide step-by-step instructions
3. Use channel-appropriate formatting
4. If feature doesn't exist, clarify limitation (don't promise future features)

**Examples from samples:**
- #1: "How to create recurring tasks?" (feature doesn't exist - clarify)
- #7: "Formula field to sum sub-issue estimates" (documented feature)
- #11: "How do i set up google calendar two-way sync?" (WhatsApp, casual)
- #16: "How can i bulk update status on 90 issues?" (bulk operations)
- #18: "How to bulk assign issues" (bulk operations)
- #27: "How do i export all issues to csv?" (WhatsApp, casual)
- #39: "How can I set up an automation that posts to Slack..." (detailed)
- #42: "Where is the keyboard shortcuts list?" (simple lookup)

**Common Sub-Patterns:**
- Bulk operations (update, assign, import/export)
- Integrations (GitHub, Slack, Calendar)
- Permissions & sharing (guest access, custom fields visibility)
- Customization (workflows, views, automations)

---

#### Category 2: Bug Reports / Technical Issues (~25%, 13 tickets)
**Characteristics:**
- Something not working as expected
- Error messages or crashes
- Performance issues
- Integration failures

**Agent Action:**
1. Collect: what happened, expected behavior, steps to reproduce
2. Create ticket with priority based on severity
3. If detailed repro provided → log and acknowledge
4. If needs logs/debugging/account access → escalate `complex_technical_issue`
5. If vague ("nothing works") → ask clarifying questions first

**Examples from samples:**
- #2: "urgent!!! my entire project board disappeared" (data loss, urgent)
- #4: "Client cannot add comments to shared project" (permissions issue)
- #6: "keeps logging me out every few minutes!!!" (angry + bug)
- #12: "Timeline view freezes on large project" (detailed repro: 420+ issues, MacBook M2, Chrome 132)
- #24: "app crashed and lost my comment draft 😭" (data loss)
- #29: "Login issues after password reset" (auth issue)
- #36: "GitHub integration not linking commits" (integration failure)
- #44: "app keeps freezing on android" (platform-specific)
- #48: "File attachment preview not working" (UI bug)

**Severity Indicators:**
- **Critical:** Data loss, complete unavailability, security
- **High:** Core feature broken, affects multiple users
- **Medium:** Feature partially working, workaround exists
- **Low:** Cosmetic, minor inconvenience

---

#### Category 3: Feedback / Feature Requests (~10%, 5 tickets)
**Characteristics:**
- "Can you add...?"
- "Do you have...?" (comparing to competitors)
- "When will you add...?" (roadmap question)
- Product suggestions

**Agent Action:**
1. Thank customer for feedback
2. If asks for ETA/roadmap → **escalate** `future_feature_or_roadmap`
3. If mentions competitor → **never mention competitor name** in response
4. If simple suggestion → acknowledge and log (don't promise)

**Examples from samples:**
- #17: "Do you have portfolio / multi-project view?" (mentions Monday.com - competitor)
- #20: "Self-hosted / on-premise option" (enterprise feature request)
- #22: "can u add dark mode toggle shortcut pls" (simple feature request)
- #28: "When will you add native OKR tracking?" (roadmap question - escalate)
- #49: "Do you provide Docker images or Helm charts?" (self-hosted)

**Critical Rules:**
- ❌ Never promise features
- ❌ Never give ETAs
- ❌ Never mention competitor names
- ✅ Escalate roadmap questions
- ✅ Acknowledge feedback warmly

---

#### Category 4: Pricing / Billing / Plans (~6%, 3 tickets)
**Characteristics:**
- Mentions: price, cost, plan, tier, upgrade, discount, invoice, billing
- Enterprise quotes
- Plan-specific features (SCIM, SSO)

**Agent Action:**
- **IMMEDIATE ESCALATION** with reason `pricing_or_billing`
- Do NOT attempt to answer
- Do NOT discuss plan differences
- Provide empathetic handoff message

**Examples from samples:**
- #5: "Pricing for Business plan – 120 users" (formal email)
- #23: "SCIM / SSO provisioning" (plan-related feature)
- #34: "Enterprise pricing quote" (250 users + dedicated support)

---

#### Category 5: Refunds / Cancellations (~6%, 3 tickets)
**Characteristics:**
- Mentions: refund, reimburse, chargeback, cancel subscription, money back
- Often accompanied by negative sentiment

**Agent Action:**
- **IMMEDIATE ESCALATION** with reason `refund_or_cancellation`
- Do NOT discuss refund policies
- Acknowledge frustration empathetically
- Hand off to billing team

**Examples from samples:**
- #13: "i want full refund for last 2 months" (WhatsApp, angry)
- #26: "Refund request – last invoice" (formal email)
- #46: "I demand a full refund immediately" (aggressive tone)

---

#### Category 6: Legal / Compliance (~6%, 3 tickets)
**Characteristics:**
- Mentions: GDPR, DPA, CCPA, contract, MSA, SLA, legal, compliance, data deletion
- Formal language
- Often from enterprise customers

**Agent Action:**
- **IMMEDIATE ESCALATION** with reason `legal_or_compliance`
- Do NOT discuss legal matters
- Do NOT provide legal documents
- Route to legal/compliance team

**Examples from samples:**
- #9: "Request for signed Data Processing Agreement" (DPA)
- #37: "GDPR data deletion request" (Article 17)
- #43: "Contract review required" (MSA and SLA)

---

#### Category 7: Security Reports (~2%, 1 ticket)
**Characteristics:**
- Mentions: vulnerability, exploit, breach, XSS, SQL injection, security issue
- May include technical details

**Agent Action:**
- **IMMEDIATE ESCALATION** with reason `security_report`
- Urgency: `urgent` or `critical`
- Thank reporter
- Do NOT discuss vulnerability details publicly
- Route to security team immediately

**Examples from samples:**
- #31: "Security vulnerability report" (XSS in comment field)

---

#### Category 8: Explicit Human Request (~2%, 1 ticket)
**Characteristics:**
- Explicit phrases: "human please", "real person", "live agent", "talk to someone"
- Often after frustration or delay

**Agent Action:**
- **IMMEDIATE ESCALATION** with reason `explicit_human_request`
- Acknowledge request
- Provide expected response time

**Examples from samples:**
- #8: "human please – this is taking too long" (WhatsApp)

---

#### Category 9: Abusive / High Negative Sentiment (~8%, 4 tickets)
**Characteristics:**
- Profanity, insults, threats
- ALL CAPS rage messages
- Sentiment score < 0.25
- Repeated exclamation marks with negative words

**Agent Action:**
- **IMMEDIATE ESCALATION** with reason `abusive_language` or `high_negative_sentiment`
- Show empathy once
- Do NOT engage with abuse
- Route to senior support

**Examples from samples:**
- #6: "this app is absolute garbage!!! keeps logging me out" (angry)
- #15: "YOUR PLATFORM IS COMPLETE TRASH AND IS COSTING ME CLIENTS" (all caps rage)
- #30: "this is ridiculous!!! nothing works today!!!" (vague + angry)
- #40: "YOUR SUPPORT IS TERRIBLE" (all caps, frustrated)

---

#### Category 10: Positive Feedback (~2%, 1 ticket)
**Characteristics:**
- Praise, thanks, appreciation
- Often followed by a question

**Agent Action:**
- Acknowledge warmly
- Answer follow-up question if present
- Log positive sentiment

**Examples from samples:**
- #16: "thanks for the fast help yesterday! now how can i..." (positive + question)
- #32: "love the new timeline view!! how do i add dependencies?" (enthusiastic)
- #38: "thx for quick fix earlier – one more q: can i hide completed issues?" (grateful)
- #50: "super happy with the new mobile app update!!" (pure positive feedback)

---

#### Category 11: Edge Cases
**Characteristics:**
- Empty submissions
- Malformed input
- Unclear intent

**Agent Action:**
- Ask for clarification
- If repeated → escalate `malformed_input`

**Examples from samples:**
- #9: Empty submission (content: "")

---

### 3.2 Channel-Specific Patterns (From Sample Analysis)

#### Email Patterns (20 tickets, 39%)
**Tone:** Formal, professional, detailed
**Length:** Longer messages with context
**Sentiment:** Generally neutral to slightly negative
**Content Type:**
- Business inquiries (pricing, enterprise features)
- Legal/compliance requests
- Detailed bug reports with reproduction steps
- Formal feature requests

**Escalation Concentration:** HIGH
- Pricing: #5, #34
- Legal: #9, #37, #43
- Refunds: #26, #46
- Security: #31

**Response Strategy:**
- Use formal greeting and signature
- Provide detailed explanations
- Structure: empathy → answer → next steps → signature
- 100-450 words acceptable

---

#### WhatsApp Patterns (20 tickets, 39%)
**Tone:** Casual, conversational, urgent
**Length:** Very short (often <20 words)
**Sentiment:** Highly volatile (ranges from angry to grateful)
**Content Type:**
- Urgent issues ("urgent!!!")
- Emotional outbursts
- Quick how-to questions
- Follow-ups to previous conversations

**Escalation Concentration:** HIGHEST for emotional/angry
- Angry: #6, #13, #30
- Human request: #8
- Positive: #16, #32, #38, #50

**Response Strategy:**
- No formal greeting/signature
- Target <280 characters
- Use emojis sparingly ✅ ⚡
- Offer "Reply 'human'" when appropriate
- Merge rapid-fire messages (wait 10 seconds)

**Common Phrases:**
- "how do i..." (casual)
- "can u..." (informal)
- "thx" / "thanks" (abbreviated)
- "yo" / "yaar" (very casual)

---

#### Web Form Patterns (11 tickets, 22%)
**Tone:** Semi-formal, focused, clear
**Length:** 50-200 words
**Sentiment:** Neutral to slightly positive
**Content Type:**
- Specific technical questions
- Feature inquiries
- Permission/access questions
- Bug reports with details

**Escalation Concentration:** MEDIUM (mostly technical)
- Feature requests: #17
- Technical issues: #4, #25, #36, #48

**Response Strategy:**
- Optional greeting if answer is short
- Clear, actionable steps
- Shorter than email but structured
- End with support contact option

---

### 3.3 Common Question Patterns (Actionable Insights)

#### Pattern 1: Bulk Operations (5 tickets)
- Bulk update status (#16)
- Bulk assign issues (#18)
- Bulk import from CSV (#45)
- Export all issues to CSV (#27)

**Agent Strategy:** These are documented features. Provide clear steps.

---

#### Pattern 2: Integrations (4 tickets)
- Google Calendar sync (#11)
- GitHub integration (#36)
- Slack automation (#39)

**Agent Strategy:** Check integration docs, provide setup steps.

---

#### Pattern 3: Permissions & Sharing (3 tickets)
- Guest access to custom fields (#33)
- Guest export permissions (#47)
- Client cannot add comments (#4)

**Agent Strategy:** Explain permission levels clearly.

---

#### Pattern 4: Feature Limitations (3 tickets)
- Recurring tasks (doesn't exist) (#1)
- Portfolio view (doesn't exist) (#17)
- Self-hosted (not available on standard plans) (#20, #49)

**Agent Strategy:**
- Clarify limitation honestly
- Don't promise future features
- If asks "when" → escalate `future_feature_or_roadmap`

---

### 3.4 Sentiment Distribution by Channel

| Channel | Positive | Neutral | Negative | Angry |
|---------|----------|---------|----------|-------|
| Email | 0% | 60% | 30% | 10% |
| WhatsApp | 20% | 30% | 30% | 20% |
| Web Form | 0% | 90% | 10% | 0% |

**Key Insight:** WhatsApp has highest emotional volatility (both positive and negative).

---

### 3.6 Priority & Urgency Assignment (From Sample Analysis)

Based on ticket characteristics, assign urgency levels:

| Urgency | Criteria | Examples from Samples | Response SLA |
|---------|----------|----------------------|--------------|
| **Critical** | Data loss, security breach, complete unavailability | #2 (project board disappeared), #31 (security vulnerability) | <15 min |
| **Urgent** | Core feature broken, angry customer, refund demand | #6 (constant logout), #13 (refund demand), #15 (all caps rage) | <1 hour |
| **High** | Feature not working, integration failure, detailed bug | #12 (timeline freeze), #36 (GitHub not linking) | <4 hours |
| **Medium** | How-to questions, feature requests, general inquiries | #7 (formula fields), #18 (bulk assign) | <24 hours |
| **Low** | Feedback, suggestions, documentation questions | #22 (dark mode request), #42 (keyboard shortcuts) | <48 hours |

**Escalation Urgency Mapping:**
- `pricing_or_billing` → Medium (unless enterprise quote → High)
- `refund_or_cancellation` → High (customer retention risk)
- `legal_or_compliance` → High (legal risk)
- `security_report` → Critical (security risk)
- `explicit_human_request` → Medium (customer preference)
- `abusive_language` → Urgent (de-escalation needed)
- `high_negative_sentiment` → Urgent (churn risk)

---

### 3.7 Keyword Triggers (Extracted from Samples)

#### Escalation Keywords (Word-Boundary Regex)

**Pricing/Billing:**
```regex
\b(price|pricing|cost|plan|tier|upgrade|discount|invoice|billing|quote|annual cost)\b
```
Examples: #5 "annual cost", #34 "pricing quote"

**Refund/Cancellation:**
```regex
\b(refund|reimburse|chargeback|cancel subscription|money back|demand.*refund)\b
```
Examples: #13 "full refund", #26 "refund request", #46 "demand a full refund"

**Legal/Compliance:**
```regex
\b(GDPR|DPA|CCPA|contract|MSA|SLA|legal|compliance|data deletion|Article 17)\b
```
Examples: #9 "DPA", #37 "GDPR Article 17", #43 "MSA and SLA"

**Security:**
```regex
\b(vulnerability|exploit|breach|XSS|SQL injection|security issue|discovered.*potential)\b
```
Examples: #31 "XSS vulnerability"

**Human Request:**
```regex
\b(human please|real person|live agent|talk to (a )?human|get me a human|someone live)\b
```
Examples: #8 "human please"

**Enterprise Features (Often Escalation):**
```regex
\b(self-hosted|on-premise|Docker|Helm|SCIM|SSO|dedicated support)\b
```
Examples: #20 "on-premise", #23 "SCIM / SSO", #49 "Docker images"

---

### 3.8 Response Templates by Category (From Sample Context)

#### Template 1: How-To (Feature Exists)
```
Hi [Name],

[Feature] is available! Here's how to use it:

1. [Step 1]
2. [Step 2]
3. [Step 3]

[Optional: Link to docs or additional tips]

Let me know if you need more help!

Best regards,
FlowForge AI Support Team
```

**Example:** Response to #18 (bulk assign)

---

#### Template 2: How-To (Feature Doesn't Exist)
```
Hi [Name],

Thanks for reaching out! Currently, [feature] isn't available in FlowForge.

[Optional: Suggest workaround if exists]

I've logged your feedback for our product team. If you'd like to discuss this further, I can connect you with our team.

Best regards,
FlowForge AI Support Team
```

**Example:** Response to #1 (recurring tasks)

---

#### Template 3: Bug Report Acknowledgment
```
Hi [Name],

Thanks for reporting this issue. I've created a ticket to track this:

**Issue:** [Brief description]
**Ticket ID:** [TKT-YYYYMMDD-###]

[If detailed repro provided:]
Our team will investigate using the details you provided:
- [Detail 1]
- [Detail 2]

[If vague:]
To help us investigate, could you share:
- What you expected to happen
- Steps to reproduce
- Browser/device info

We'll update you as soon as we have more information.

Best regards,
FlowForge AI Support Team
```

**Example:** Response to #12 (timeline freeze - detailed repro)

---

#### Template 4: Escalation Handoff (Pricing)
```
Hi [Name],

Thanks for your interest in FlowForge!

I'm connecting you with our sales team who can provide detailed pricing information and discuss your specific needs.

You should hear back within [SLA time].

Best regards,
FlowForge AI Support Team
```

**Example:** Response to #5, #34

---

#### Template 5: Escalation Handoff (Angry Customer)
```
Hi [Name],

I can see you're frustrated, and I want to help get this resolved right away.

I'm connecting you with our senior support team who can give this the immediate attention it needs.

You should hear back within [SLA time].

Best regards,
FlowForge AI Support Team
```

**Example:** Response to #15, #40

---

#### Template 6: WhatsApp Casual Response
```
[Feature] is here! ✅

Try this:
1) [Step 1]
2) [Step 2]

Need more help? Reply "human" anytime!
```

**Example:** Response to #11 (Google Calendar sync)

---

#### Template 7: Positive Feedback Acknowledgment
```
Thanks so much! 🎉 We're glad you're enjoying [feature]!

For [their question]:
[Answer]

Anything else we can help with?
```

**Example:** Response to #32, #50

---

### 3.9 Critical "Don't Do" List (From Sample Analysis)

Based on sample tickets, the agent must NEVER:

1. ❌ **Discuss pricing** (even if it knows the answer)
   - Samples: #5, #23, #34

2. ❌ **Promise features or ETAs**
   - Samples: #17 (portfolio view), #28 (OKR module)

3. ❌ **Mention competitor names**
   - Sample: #17 mentions "Monday.com" - agent must not repeat this

4. ❌ **Process refunds or discuss refund policies**
   - Samples: #13, #26, #46

5. ❌ **Provide legal documents or advice**
   - Samples: #9 (DPA), #37 (GDPR), #43 (MSA/SLA)

6. ❌ **Discuss security vulnerabilities in detail**
   - Sample: #31 (XSS) - acknowledge and escalate immediately

7. ❌ **Engage with abuse or argue with angry customers**
   - Samples: #6, #15, #30, #40 - show empathy once, then escalate

8. ❌ **Guess or hallucinate answers**
   - If not in docs after 2 searches → escalate

9. ❌ **Ignore explicit human requests**
   - Sample: #8 "human please" - must escalate immediately

10. ❌ **Make assumptions about enterprise features**
    - Samples: #20, #49 (self-hosted) - escalate for accurate info

---

### 3.10 Success Metrics (Derived from Sample Analysis)

Based on the 51 sample tickets:

| Metric | Target | Calculation |
|--------|--------|-------------|
| **Auto-Resolution Rate** | 40-50% | How-to questions that can be fully answered |
| **Escalation Rate** | 35-40% | Pricing, legal, refunds, security, human requests |
| **Bug Intake Rate** | 20-25% | Technical issues requiring investigation |
| **First Response Time** | <2 min | All channels (automated) |
| **Escalation Accuracy** | >95% | No false negatives on restricted topics |
| **Sentiment Preservation** | >80% | Don't make angry customers angrier |
| **Cross-Channel ID Accuracy** | >90% | Correctly link customers across channels |

**Sample Breakdown:**
- Auto-resolvable: ~17 tickets (33%) - how-to questions with documented answers
- Immediate escalation: ~18 tickets (35%) - pricing, legal, refunds, security, human requests
- Bug intake: ~13 tickets (25%) - technical issues
- Edge cases: ~3 tickets (6%) - empty, unclear, or special handling

---

## 3.5 Core Components
1. **Channel Ingestion Layer**
   - Gmail API (email ingestion)
   - WhatsApp Business API (text messages only)
   - Web Form API endpoint (POST)

2. **Message Normalizer**
   - Converts all inbound messages to a unified structure
   - Extracts channel metadata (sender, subject, timestamps)

3. **Identity Resolution Service**
   - Creates/updates customer profiles
   - Links conversations only when identity confidence is high

4. **Ticket & Conversation Store**
   - Persists ticket state and full message history
   - Tracks escalation status and metadata

5. **Decision Engine**
   - Escalation rule evaluation
   - Sentiment scoring and trend tracking
   - Conversation loop detection
   - WhatsApp message-count tracking

6. **Knowledge Base Search**
   - Semantic search over `product-docs.md`
   - Maximum **2 searches per ticket**

7. **Response Generator**
   - Channel-specific tone and length
   - Guardrails: forbidden phrases, competitor blocklist

8. **Escalation Router**
   - Emits escalation event with full context
   - Hands off to human support workflow

---

## 4) Canonical Data Models

### 4.1 Normalized Inbound Message
```json
{
  "message_id": "UUID",
  "channel": "email | whatsapp | web_form",
  "from": {
    "email": "string|null",
    "phone": "string|null",
    "display_name": "string|null"
  },
  "subject": "string|null",
  "content_text": "string",
  "received_at": "ISO8601"
}
```

### 4.2 Ticket Model
```json
{
  "ticket_id": "TKT-YYYYMMDD-###",
  "channel": "email | whatsapp | web_form",
  "customer_profile_id": "UUID",
  "subject": "string|null",
  "status": "open | pending_escalation | escalated | resolved | closed",
  "created_at": "ISO8601",
  "updated_at": "ISO8601",
  "knowledge_base_searches": 0,
  "search_queries": [],
  "sentiment_score": 0.0,
  "sentiment_trend": [],
  "language": "en | ur-Latn | ur | es | ...",
  "message_count": 0,
  "escalation": {
    "is_escalated": false,
    "reason": "string|null",
    "urgency": "low|medium|high|urgent|critical|null",
    "escalated_at": "ISO8601|null"
  }
}
```

---

## 5) Single Source of Truth — Escalation Rules

### 5.1 Mandatory Escalation Reason Codes

1. `pricing_or_billing`
2. `refund_or_cancellation`
3. `legal_or_compliance`
4. `security_report`
5. `explicit_human_request`
6. `abusive_language`
7. `high_negative_sentiment`
8. `no_information_found`
9. `complex_technical_issue`
10. `account_deletion_or_export`
11. `future_feature_or_roadmap`
12. `language_barrier`
13. `conversation_length_exceeded`
14. `conversation_loop`
15. `malformed_input`

### 5.2 Deterministic Thresholds

**Sentiment**
- Escalate if `sentiment_score < 0.25`
- Watchlist if `0.25 ≤ sentiment_score < 0.40`

**Knowledge Base**
- Max 2 searches, then escalate `no_information_found`

**Conversation Loops**
- Same issue repeated 3 times → `conversation_loop`

**WhatsApp Friction**
- `message_count > 10` unresolved → `conversation_length_exceeded`

**Language Barrier**
- Non-English + complex or low confidence → `language_barrier`

### 5.3 Escalation Rule Table (QA Reference)

| Category | Trigger | Action | Reason |
|----------|---------|--------|--------|
| Pricing/Billing | price, plan, invoice | Escalate | `pricing_or_billing` |
| Refunds | refund, chargeback | Escalate | `refund_or_cancellation` |
| Legal | GDPR, DPA, contract | Escalate | `legal_or_compliance` |
| Security | breach, exploit | Escalate | `security_report` |
| Human request | “human please” | Escalate | `explicit_human_request` |
| Abuse | insults, threats | Escalate | `abusive_language` |
| Negative sentiment | score < 0.25 | Escalate | `high_negative_sentiment` |
| KB miss | 2 failed searches | Escalate | `no_information_found` |
| Complex tech | needs logs/repro | Escalate | `complex_technical_issue` |
| Account deletion | delete/export | Escalate | `account_deletion_or_export` |
| Roadmap | ETA, “when will you add” | Escalate | `future_feature_or_roadmap` |
| Language barrier | non-English + complex | Escalate | `language_barrier` |
| WhatsApp overload | >10 msgs | Escalate | `conversation_length_exceeded` |
| Loop | 3 repeats | Escalate | `conversation_loop` |
| Empty input | blank after retry | Escalate | `malformed_input` |

---

## 6) Identity Linking Policy (Safety-First)

### 6.1 Confidence Levels

**High Confidence (Auto-link allowed)**
- Same verified email OR same verified WhatsApp phone

**Medium Confidence**
- Ticket reference + time proximity + similar issue
- → Ask one verification question

**Low Confidence (Never auto-link)**
- Name similarity only
- Writing style or sentiment similarity
- Time proximity alone
- Shared business WhatsApp numbers

### 6.2 Verification (Non-sensitive)

✅ **Ask for:**
- Workspace name
- Signup email
- Ticket ID

❌ **Never ask for:**
- Passwords, OTPs, or payment details

---

## 7) Critical Edge Cases (Text-Only)

### Edge Case 1: Empty or Malformed Input
- Detect blank/whitespace-only content
- Ask once to resend
- If repeated → escalate `malformed_input`

### Edge Case 2: Mixed Intent
- Example: “How do I create tasks? Also what’s your pricing?”
- **Rule:** Restricted intent wins
- Escalate immediately, do not partially answer pricing/legal/refund

### Edge Case 3: False Sentiment Positives
- ALL CAPS ≠ anger by default
- Require negative keywords + low sentiment to escalate

### Edge Case 4: Cross-Channel Context Loss
- “As I mentioned earlier…”
- If identity linked → continue
- Else → request workspace/email/ticket ID

### Edge Case 5: Keyword False Positives
- Use word-boundary regex
- Avoid substring traps (price in appreciate)

### Edge Case 6: Repeated Escalations
- If already escalated and pending:
  - Provide status + SLA
  - Do not create duplicate escalation

### Edge Case 7: Documentation Gaps
- Feature exists but not documented
- After 2 searches → escalate `no_information_found`
- Log documentation gap

### Edge Case 8: Ambiguous “Human”
- Escalate only on explicit phrases:
  - “human please”, “real person”, “live agent”
- Ignore: “human-readable”, “human error”

### Edge Case 9: WhatsApp Rapid Bursts
- Merge short messages sent within 8–12 seconds
- Respond once with full context

### Edge Case 10: Competitor Mention
- Never mention competitor names in replies
- Migration/import → answer neutrally
- Comparison/roadmap → escalate

---

## 8) Multilingual Handling (Text-Only)

### 8.1 Language Detection
- English (en)
- Roman Urdu (ur-Latn)
- Urdu script (ur)
- Spanish (es)

### 8.2 Policy
- Simple documented query → bilingual response allowed
- Complex or low-confidence → escalate `language_barrier`

### 8.3 Safe WhatsApp Template
```
Main samajh gaya — I can help. ✅

Try this:
1) [English UI step]
2) [English UI step]

Agar issue continue kare, reply “human”.
```

---

## 9) Channel Response Constraints

### Email
- **Length:** 100–450 words
- **Structure:** Empathy → Answer → Next step → Signature
- **Mandatory signature:**
```
Best regards,
FlowForge AI Support Team
support@flowforge.app
https://flowforge.app
(This response was generated by our AI assistant — feel free to reply for more help)
```

### WhatsApp
- **Target:** <280 characters per message
- Split long answers
- Emojis allowed sparingly ✅ ⚡
- Offer “Reply ‘human’” when appropriate

### Web Form
- Clear, actionable steps
- Shorter than email
- End with support contact

---

## 10) Approved Verification Questions

### WhatsApp
- “What’s your workspace name or email?”
- “Is this the same issue or a new one?”
- “Continue here or via email?”

### Email
- “Confirm the workspace name associated with your account.”
- “If you contacted us on WhatsApp, share the last 4 digits of the phone number.”

### Web Form
- “Confirm your workspace name or signup email.”

---

## 11) Standard Escalation Payload

```json
{
  "ticket_id": "string",
  "reason": "pricing_or_billing | refund_or_cancellation | legal_or_compliance | security_report | explicit_human_request | abusive_language | high_negative_sentiment | no_information_found | complex_technical_issue | account_deletion_or_export | future_feature_or_roadmap | language_barrier | conversation_length_exceeded | conversation_loop | malformed_input",
  "urgency": "low | medium | high | urgent | critical",
  "short_summary": "1-2 sentence overview",
  "full_conversation_context": "complete message history",
  "channel": "email | whatsapp | web_form",
  "customer_id": "email or phone",
  "sentiment_score": 0.0,
  "knowledge_base_searches": 0
}
```

---

## 12) Implementation Checklist (Hackathon)

### Core Agent Loop
- [ ] Channel ingestion (email, WhatsApp text, web form)
- [ ] Normalization
- [ ] Identity resolution
- [ ] Sentiment + language detection
- [ ] Knowledge-base search (max 2)
- [ ] Response generation
- [ ] Escalation routing

### Guardrails & QA
- [ ] Forbidden topics filter
- [ ] Competitor word filter
- [ ] Word-boundary regex tests
- [ ] Conversation loop tests
- [ ] WhatsApp burst handling tests

---

## 13) Final Guiding Principle

**When in doubt between answering and escalating — always escalate.**

False escalations are safer than:
- Wrong answers
- Missed pricing/legal/security triggers
- Customer frustration

**Escalation is intelligent routing, not failure.**