"""
escalation.py — Step 3 (decision gate) of the loop.

Uses word-boundary regex (never substring) to detect restricted topics.
Returns an EscalationDecision with reason + urgency.
"""

import re
from dataclasses import dataclass
from typing import Optional

from .normalizer import InboundMessage


@dataclass
class EscalationDecision:
    should_escalate: bool
    reason: Optional[str]       # reason code from discovery-log
    urgency: Optional[str]      # low | medium | high | urgent | critical
    explanation: str            # human-readable note


# ── escalation rule table ─────────────────────────────────────────────────────
# Each rule: (pattern, reason_code, urgency)
# Patterns use word-boundary \b to avoid substring false positives.

_RULES = [
    # Pricing / billing
    (
        r'\b(pric(?:e|ing)|cost|tier|upgrade|discount|invoice|billing|quote|annual cost|subscription fee|payment|trial)\b'
        r'|\b(pricing plans?|upgrade plans?|business plans?|free plans?|paid plans?|starter plans?|pro plans?|enterprise plans?)\b',
        "pricing_or_billing",
        "medium",
    ),
    # Refund / cancellation
    (
        r'\b(refund|reimburse|chargeback|cancel(?:lation)?|money back)\b',
        "refund_or_cancellation",
        "high",
    ),
    # Legal / compliance
    (
        r'\b(gdpr|dpa|ccpa|legal|compliance|contract|msa|sla|data deletion|article 17|lawsuit|sue|attorney|lawyer|data processing agreement|privacy policy)\b',
        "legal_or_compliance",
        "high",
    ),
    # Security
    (
        r'\b(vulnerabilit(?:y|ies)|exploit|breach|xss|sql injection|security (?:issue|bug|flaw)|credentials? leak)\b',
        "security_report",
        "critical",
    ),
    # Explicit human request
    (
        r'\b(human please|live agent|real person|talk to (a )?human|speak to (a )?human|get me a human|someone live|not a bot)\b',
        "explicit_human_request",
        "medium",
    ),
    # Future features / roadmap
    (
        r'\b(roadmap|when will you add|okr|portfolio view|on.?premise|self.?host(?:ed)?|docker|helm|scim|sso provision)\b',
        "future_feature_or_roadmap",
        "medium",
    ),
    # Account deletion / data export
    (
        r'\b(delete (?:my )?account|remove (?:my )?data|data export|gdpr deletion|right to be forgotten)\b',
        "account_deletion_or_export",
        "high",
    ),
]

# Abusive / high negative sentiment keywords
_ABUSE_PATTERNS = [
    r'\b(garbage|trash|terrible|useless|broken|worst|stupid|idiot|hate|scam|fraud)\b',
    r'!!!+',                          # 3+ exclamation marks
]

# Positive keywords that dampen false-positive anger detection
_POSITIVE_KEYWORDS = re.compile(
    r'\b(love|great|thanks|thank you|awesome|amazing|appreciate|happy|excellent|good|like)\b',
    re.IGNORECASE,
)

# Competitors — never mention in responses
COMPETITORS = [
    "linear", "asana", "jira", "monday", "clickup", "notion", "trello",
]


# ── public API ────────────────────────────────────────────────────────────────

def check(message: InboundMessage, kb_search_count: int = 0) -> EscalationDecision:
    """
    Run all escalation checks against a normalized message.
    Short-circuits on first match (highest-priority rules first).

    Parameters
    ----------
    message          : normalized InboundMessage
    kb_search_count  : how many knowledge-base searches have already been done
    """
    text = (message.content or "").lower()
    subject_text = (message.subject or "").lower()
    full_text = f"{subject_text} {text}".strip()

    # 1. Empty / malformed
    if not message.content or not message.content.strip():
        return EscalationDecision(
            should_escalate=False,     # ask to resend first; escalate on retry
            reason=None,
            urgency=None,
            explanation="Empty message — ask customer to resend.",
        )

    # 2. Keyword-based restricted-topic rules
    for pattern, reason, urgency in _RULES:
        if re.search(pattern, full_text, re.IGNORECASE):
            return EscalationDecision(
                should_escalate=True,
                reason=reason,
                urgency=urgency,
                explanation=f"Keyword match for '{reason}' detected.",
            )

    # 3. Abusive / high negative sentiment (heuristic)
    if _is_abusive(full_text):
        return EscalationDecision(
            should_escalate=True,
            reason="abusive_language",
            urgency="urgent",
            explanation="High negative sentiment or abusive language detected.",
        )

    # 3.5. Thank-you / acknowledgment messages (no escalation needed)
    if _is_acknowledgment(full_text):
        return EscalationDecision(
            should_escalate=False,
            reason=None,
            urgency=None,
            explanation="Customer acknowledgment/thank-you message — no action needed.",
        )

    # 4. Knowledge-base exhausted
    if kb_search_count >= 2:
        return EscalationDecision(
            should_escalate=True,
            reason="no_information_found",
            urgency="medium",
            explanation="Knowledge base searched twice without a relevant result.",
        )

    # 5. No escalation
    return EscalationDecision(
        should_escalate=False,
        reason=None,
        urgency=None,
        explanation="No escalation triggers detected.",
    )


def _is_abusive(text: str) -> bool:
    """
    True only when BOTH conditions hold:
      - at least one negative keyword / pattern
      - no positive keywords (to avoid false positives like "I LOVE the feature BUT...")
    """
    has_negative = any(
        re.search(p, text, re.IGNORECASE) for p in _ABUSE_PATTERNS
    )
    has_positive = bool(_POSITIVE_KEYWORDS.search(text))

    return has_negative and not has_positive


def _is_acknowledgment(text: str) -> bool:
    """
    Detect thank-you and acknowledgment messages that don't need a response.
    Returns True for messages like "thanks!", "got it", "appreciate it".
    """
    # Acknowledgment patterns
    ack_patterns = [
        r'\b(thank(?:s| you)|thx|ty)\b',
        r'\b(appreciate|grateful)\b',
        r'\b(got it|understood|makes sense|clear now)\b',
        r'\b(perfect|great|awesome|excellent|wonderful)\s*[!.]*\s*$',
    ]

    has_acknowledgment = any(re.search(p, text, re.IGNORECASE) for p in ack_patterns)

    # Must be short (< 50 chars) and have no question marks
    is_short = len(text) < 50
    has_question = '?' in text

    return has_acknowledgment and is_short and not has_question


def escalation_response(decision: EscalationDecision, channel: str, customer_name: str = "") -> str:
    """
    Return a channel-appropriate escalation message to send to the customer.
    """
    name_part = f" {customer_name.split()[0]}" if customer_name else ""

    reason_messages = {
        "pricing_or_billing":       "our sales team who can provide detailed pricing information",
        "refund_or_cancellation":   "our billing team who handles refund and cancellation requests",
        "legal_or_compliance":      "our legal and compliance team",
        "security_report":          "our security team immediately",
        "explicit_human_request":   "a member of our support team",
        "future_feature_or_roadmap": "our product team who can share what we're working on",
        "account_deletion_or_export": "our team who handles account and data requests",
        "abusive_language":         "our senior support team",
        "no_information_found":     "our team who can look into this in more detail",
    }

    team_desc = reason_messages.get(decision.reason, "our support team")

    if channel == "whatsapp":
        return (
            f"I'm connecting you with {team_desc} right now. "
            f"You'll hear back shortly. ⚡\n\n"
            f"Reply 'human' anytime to reach a live agent."
        )
    elif channel == "email":
        return (
            f"Hi{name_part},\n\n"
            f"I'm connecting you with {team_desc}.\n\n"
            f"You should hear back within our normal SLA window.\n\n"
            f"Best regards,\n"
            f"FlowForge AI Support Team\n"
            f"support@flowforge.app\n"
            f"https://flowforge.app\n"
            f"(This response was generated by our AI assistant — feel free to reply for more help)"
        )
    else:  # web_form
        return (
            f"Hi{name_part},\n\n"
            f"I'm connecting you with {team_desc}.\n\n"
            f"You should hear back shortly.\n\n"
            f"Need more help? Email us at support@flowforge.app"
        )
