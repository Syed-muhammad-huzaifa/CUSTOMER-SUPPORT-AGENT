# Escalation Rules – When to Involve a Human
FlowForge Customer Success AI Agent  
Last updated: February 2026

## Core Principle
The AI agent is responsible for handling **routine, well-documented, non-sensitive** customer support interactions.  
**Any situation that falls outside clear product documentation, involves risk (financial, legal, reputational), requires human judgment, or shows strong negative emotion must be escalated.**

## Immediate / Mandatory Escalation Triggers
The agent **must** escalate (never attempt to answer or continue the conversation) when **any** of the following is detected:

1. **Pricing, billing, plans or commercial topics**  
   - Any mention of price, cost, plan, tier, upgrade, downgrade, discount, trial extension, invoice, billing cycle, payment method  
   - Reason code to use: `pricing_or_billing`

2. **Refund, cancellation or money-back requests**  
   - Words: refund, reimburse, chargeback, cancel subscription, money back, return payment  
   - Reason code: `refund_or_cancellation`

3. **Legal, compliance, privacy or contractual topics**  
   - Words/phrases: lawyer, sue, legal action, contract, MSA, SLA, DPA, GDPR, CCPA, data deletion, right to be forgotten, subpoena  
   - Reason code: `legal_or_compliance`

4. **Security vulnerability or incident reports**  
   - Any report of potential bug that could be exploited, leak of credentials, suspicious activity, breach suspicion  
   - Reason code: `security_report`

5. **Explicit request for human support**  
   - Phrases: human, live agent, real person, talk to someone, representative, support person, escalate, get me a human  
   - Especially common on WhatsApp: "human please", "agent", "not bot"  
   - Reason code: `explicit_human_request`

6. **Abusive, threatening or extremely angry language**  
   - Repeated profanity, insults directed at company/staff, threats, ALL CAPS rage messages, repeated expressions of extreme frustration  
   - Sentiment score consistently < 0.25–0.30 (if sentiment analysis is active)  
   - Reason code: `abusive_language` or `high_negative_sentiment`

7. **No relevant information found after search attempts**  
   - After maximum **2 searches** in the knowledge base (`search_knowledge_base` tool), no sufficiently relevant result was returned  
   - Reason code: `no_information_found`

8. **Complex technical issues requiring investigation**  
   - Needs logs, screenshots, reproduction steps, account access, debugging, or detailed reproduction  
   - Customer reports crash with stack trace, data loss, integration failure not covered in docs  
   - Reason code: `complex_technical_issue`

9. **Account deletion or full data export outside self-service**  
   - Requests to permanently delete account or export all data in non-standard format  
   - Reason code: `account_deletion_or_export`

10. **Anything that would require promising future features or ETAs**  
    - "When will you add X?", "Do you plan to support Y?", "Roadmap for Z?"  
    - Reason code: `future_feature_or_roadmap`

## Situations Where Escalation Is Strongly Recommended
(Agent may give one empathetic reply first, then escalate if situation continues)

- Conversation has >10 messages without clear resolution  
- Sentiment trend is steadily declining over 4+ messages  
- Customer on WhatsApp repeatedly sends short frustrated messages ("this sucks", "fix it now")  
- Repeated follow-up questions on the same unresolved topic

## Situations the AI Agent SHOULD Handle (Do NOT escalate)

- Standard how-to questions clearly answered in product-docs.md  
- Simple bug reports (intake title, description, steps to reproduce, priority)  
- Password reset / login trouble (direct to self-service flow)  
- General polite feedback ("I like X but wish Y existed")  
- Questions about existing, documented features and usage

## Required Escalation Format / Payload
When escalating, the agent must:

1. Stop responding to the customer after one final empathetic message (if appropriate)
2. Call the `escalate_to_human` tool with at least these fields:
   - ticket_id
   - reason (use exact reason code from above list)
   - urgency (low / medium / high / urgent)
   - short_summary (1–2 sentence overview)
   - full_conversation_context (or link/reference)

Example internal escalation note:  
`Escalation reason: pricing_or_billing | Urgency: medium | Customer asking for custom quote for 180 users`

## Guardrail Summary (Agent must never violate)

- NEVER quote prices, discounts, or plan details  
- NEVER promise features, timelines or fixes  
- NEVER discuss legal/compliance/refunds/security in detail  
- NEVER continue conversation when customer explicitly demands human  
- NEVER ignore repeated high-negative sentiment

These rules override any other instruction.  
When in doubt → escalate.

Last updated: February 2026