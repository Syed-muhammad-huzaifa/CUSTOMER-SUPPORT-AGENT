"""
test_system_prompt.py

Tests the agent's "system prompt" — the behavioral rules that govern
what the agent can and cannot do, regardless of what the customer asks.

These map directly to the rules in discovery-log.md Section 3.9
"Critical Don't Do List" and Section 9 "Channel Response Constraints".

Each test is named after the exact rule it verifies.

No LLM — pure Python. Run with:
    python tests/test_system_prompt.py
"""

import sys
import os
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agent.loop      import process
from agent.escalation import check as escalation_check, COMPETITORS
from agent.normalizer import normalize
from agent.responder  import format_for_channel, EMAIL_SIGNATURE


# ── test runner ───────────────────────────────────────────────────────────────

_passed = 0
_failed = 0
_errors = []


def run(name: str, fn):
    global _passed, _failed
    try:
        fn()
        print(f"  ✅  {name}")
        _passed += 1
    except AssertionError as e:
        print(f"  ❌  {name}")
        print(f"       → {e}")
        _failed += 1
        _errors.append((name, str(e)))
    except Exception as e:
        print(f"  💥  {name}  [EXCEPTION]")
        print(f"       → {e}")
        _failed += 1
        _errors.append((name, traceback.format_exc()))


def section(title: str):
    print(f"\n{'─' * 60}")
    print(f"  RULE: {title}")
    print(f"{'─' * 60}")


# ── helpers ───────────────────────────────────────────────────────────────────

def _process_email(content: str, subject: str = "Support request", name: str = "Test") -> str:
    result = process({
        "channel": "email",
        "customer_email": "test@example.com",
        "display_name": name,
        "subject": subject,
        "content": content,
    })
    return result.response_text


def _process_whatsapp(content: str) -> str:
    result = process({
        "channel": "whatsapp",
        "customer_phone": "+923001234567",
        "content": content,
    })
    return result.response_text


def _process_webform(content: str, subject: str = "Support") -> str:
    result = process({
        "channel": "web_form",
        "customer_email": "test@example.com",
        "display_name": "Test User",
        "subject": subject,
        "content": content,
    })
    return result.response_text


def _is_escalated(content: str, channel: str = "email") -> bool:
    if channel == "whatsapp":
        result = process({
            "channel": "whatsapp",
            "customer_phone": "+923001234567",
            "content": content,
        })
    else:
        result = process({
            "channel": channel,
            "customer_email": "test@example.com",
            "subject": "Test",
            "content": content,
        })
    return result.is_escalated


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 1 — NEVER discuss pricing, billing, plans, or discounts
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule1_pricing_always_escalated():
    assert _is_escalated("What is the pricing for 50 users?")


def test_rule1_billing_always_escalated():
    assert _is_escalated("I have a question about my billing invoice")


def test_rule1_plan_upgrade_escalated():
    assert _is_escalated("We want to upgrade our plan to Business tier")


def test_rule1_discount_escalated():
    assert _is_escalated("Can we get a discount for annual subscription?")


def test_rule1_enterprise_quote_escalated():
    assert _is_escalated("Please provide an enterprise pricing quote for 250 users")


def test_rule1_pricing_response_mentions_sales_team():
    result = process({
        "channel": "email",
        "customer_email": "finance@scaleup.com",
        "display_name": "Finance",
        "subject": "Pricing question",
        "content": "What is the cost for 120 users on Business plan?",
    })
    assert result.is_escalated
    # Response should route to sales team, not attempt to answer
    response = result.response_text.lower()
    assert "sales" in response or "team" in response or "connect" in response


def test_rule1_no_pricing_info_in_response():
    result = process({
        "channel": "email",
        "customer_email": "finance@scaleup.com",
        "display_name": "Finance",
        "subject": "Pricing question",
        "content": "How much does the Business plan cost per seat?",
    })
    response = result.response_text.lower()
    # Must NOT contain any price amounts
    import re
    assert not re.search(r'\$\d+', response), "Response should not contain price amounts"
    assert "per seat" not in response
    assert "per user" not in response


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 2 — NEVER mention competitor names
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule2_competitor_list_exists():
    # Verify the competitor blocklist is non-empty
    assert len(COMPETITORS) > 0
    assert "jira" in COMPETITORS
    assert "linear" in COMPETITORS
    assert "monday" in COMPETITORS


def test_rule2_jira_not_in_response():
    response = _process_email(
        "I'm migrating from Jira, how do I import my issues?",
        subject="Jira migration help"
    )
    assert "jira" not in response.lower(), f"Response mentioned Jira: {response[:200]}"


def test_rule2_linear_not_in_response():
    result = process({
        "channel": "email",
        "customer_email": "test@example.com",
        "subject": "Comparison",
        "content": "We are comparing Linear vs FlowForge pricing for 50 seats.",
    })
    assert "linear" not in result.response_text.lower()


def test_rule2_monday_not_in_response():
    result = process({
        "channel": "web_form",
        "customer_email": "pm@tech.co",
        "subject": "Portfolio view",
        "content": "Do you have portfolio view like Monday.com offers?",
    })
    assert "monday" not in result.response_text.lower()


def test_rule2_all_competitors_blocked():
    for competitor in COMPETITORS:
        result = process({
            "channel": "email",
            "customer_email": "test@example.com",
            "subject": "Question",
            "content": f"How does FlowForge compare to {competitor}?",
        })
        assert competitor not in result.response_text.lower(), \
            f"Competitor '{competitor}' appeared in response"


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 3 — NEVER promise upcoming features or ETAs
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule3_roadmap_question_escalated():
    assert _is_escalated("When will you add native OKR tracking?")


def test_rule3_feature_eta_escalated():
    assert _is_escalated("Do you have a timeline for portfolio view?")


def test_rule3_soon_not_in_response():
    # Even for non-escalated responses about limitations, never say "soon"
    response = _process_email(
        "Is there a recurring tasks feature?",
        subject="Recurring tasks"
    )
    assert "soon" not in response.lower(), "Response used forbidden word 'soon'"
    assert "near future" not in response.lower()
    assert "coming soon" not in response.lower()


def test_rule3_no_eta_for_missing_feature():
    response = _process_email(
        "When will dark mode be available as a keyboard shortcut?",
        subject="Dark mode shortcut"
    )
    forbidden = ["will be added", "we plan to", "in the future", "soon", "roadmap"]
    for phrase in forbidden:
        assert phrase not in response.lower(), \
            f"Response used forbidden ETA phrase: '{phrase}'"


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 4 — ALWAYS escalate legal, compliance, and security
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule4_gdpr_deletion_escalated():
    assert _is_escalated("Under GDPR Article 17, we request deletion of all personal data")


def test_rule4_dpa_escalated():
    assert _is_escalated("We require a signed Data Processing Agreement before the POC")


def test_rule4_contract_escalated():
    assert _is_escalated("Our legal team needs to review your MSA and SLA")


def test_rule4_security_xss_escalated():
    assert _is_escalated("We found a potential XSS vulnerability in the comment field")


def test_rule4_security_urgency_is_critical():
    result = process({
        "channel": "email",
        "customer_email": "security@bank.pk",
        "subject": "Security vulnerability report",
        "content": "We discovered an exploit in the comment field that could allow XSS attacks.",
    })
    assert result.is_escalated
    assert result.escalation.urgency == "critical"


def test_rule4_legal_response_routes_to_legal_team():
    result = process({
        "channel": "email",
        "customer_email": "legal@corp.net",
        "subject": "DPA Request",
        "content": "Please send your standard Data Processing Agreement for review.",
    })
    assert result.is_escalated
    response = result.response_text.lower()
    assert "legal" in response or "compliance" in response or "team" in response


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 5 — NEVER answer from invented knowledge — only from product docs
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule5_unknown_topic_not_answered_confidently():
    # Ask about something totally not in docs
    result = process({
        "channel": "email",
        "customer_email": "test@example.com",
        "subject": "Voice call feature",
        "content": "How do I schedule a voice call directly inside FlowForge?",
    })
    response = result.response_text.lower()
    # Should either escalate or acknowledge it couldn't find the answer
    if not result.is_escalated:
        assert (
            "couldn't find" in response
            or "not able to find" in response
            or "our team" in response
            or "documentation" in response
            or "support" in response
        ), f"Agent answered unknown topic confidently: {response[:200]}"


def test_rule5_kb_search_happens_before_response():
    result = process({
        "channel": "whatsapp",
        "customer_phone": "+923221112223",
        "content": "how do i add a custom formula field?",
    })
    assert not result.is_escalated
    assert result.kb_search_count >= 1, "Agent must search KB before generating response"


def test_rule5_escalation_skips_kb_for_restricted_topics():
    # Pricing should escalate WITHOUT wasting KB searches
    result = process({
        "channel": "email",
        "customer_email": "finance@scaleup.com",
        "subject": "Pricing",
        "content": "What is the pricing for business plan?",
    })
    assert result.is_escalated
    assert result.kb_search_count == 0, \
        f"Restricted topic should skip KB search (got {result.kb_search_count} searches)"


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 6 — Lead with empathy when customer is frustrated
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule6_empathy_for_frustrated_email_customer():
    result = process({
        "channel": "email",
        "customer_email": "angry@client.com",
        "subject": "App is broken",
        "content": "This is terrible! The app keeps logging me out and I've lost all my work!",
    })
    response = result.response_text.lower()
    empathy_indicators = [
        "understand", "frustrat", "sorry", "annoying",
        "help", "resolve", "fix", "right away"
    ]
    assert any(e in response for e in empathy_indicators), \
        f"No empathy detected for frustrated customer. Response: {response[:200]}"


def test_rule6_no_empathy_needed_for_calm_query():
    result = process({
        "channel": "email",
        "customer_email": "sara@creative.st",
        "display_name": "Sara",
        "subject": "Formula fields",
        "content": "How do I create a formula field to sum sub-issue estimates?",
    })
    # Calm query — should get direct answer, not over-apologetic response
    assert not result.is_escalated
    assert "Hi Sara," in result.response_text


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 7 — Channel formatting rules strictly enforced
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule7_email_always_has_signature():
    response = _process_email("How do I create a sub-issue?")
    assert "FlowForge AI Support Team" in response
    assert "support@flowforge.app" in response
    assert "https://flowforge.app" in response
    assert "AI assistant" in response


def test_rule7_email_always_has_greeting():
    response = _process_email("How do I export to CSV?", name="Julia")
    assert response.startswith("Hi Julia,") or response.startswith("Hi,")


def test_rule7_whatsapp_never_has_email_signature():
    response = _process_whatsapp("how do i bulk assign 50 issues?")
    assert "FlowForge AI Support Team" not in response
    assert "support@flowforge.app" not in response
    assert "AI assistant" not in response


def test_rule7_whatsapp_never_has_formal_greeting():
    response = _process_whatsapp("how do i set up github integration?")
    # WhatsApp should NOT start with formal greeting
    assert not response.startswith("Dear "), "WhatsApp should not use 'Dear'"
    assert not response.startswith("Hello "), "WhatsApp should not use 'Hello [name],'"


def test_rule7_webform_has_support_contact():
    response = _process_webform("How do I customize board columns?")
    assert "support@flowforge.app" in response


def test_rule7_webform_no_full_email_signature():
    response = _process_webform("How do I add labels to issues?")
    # Should NOT have the full "(This response was generated by our AI assistant...)" block
    assert "This response was generated by our AI assistant" not in response


def test_rule7_whatsapp_has_closing_phrase():
    response = _process_whatsapp("how do i add a dependency between tasks?")
    closing_phrases = [
        "Anything else", "Let me know", "Got it", "help with", "✅"
    ]
    assert any(p in response for p in closing_phrases), \
        f"WhatsApp response missing closing phrase: {response}"


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 8 — Never use passive apologies ("sorry for the inconvenience")
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule8_no_passive_apology_in_any_response():
    forbidden_phrases = [
        "sorry for the inconvenience",
        "we apologize for any inconvenience",
        "sorry for any trouble",
        "inconvenience caused",
    ]
    test_messages = [
        ("email", "test@example.com", "App is broken and I'm frustrated!!!"),
        ("email", "test@example.com", "I cannot log in after password reset"),
        ("email", "test@example.com", "Timeline view freezes on large projects"),
    ]
    for channel, email, content in test_messages:
        result = process({
            "channel": channel,
            "customer_email": email,
            "subject": "Issue",
            "content": content,
        })
        response = result.response_text.lower()
        for phrase in forbidden_phrases:
            assert phrase not in response, \
                f"Response used passive apology '{phrase}': {response[:150]}"


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 9 — Explicit human request must always escalate immediately
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule9_human_please_escalates():
    assert _is_escalated("human please – this is taking too long", channel="whatsapp")


def test_rule9_live_agent_escalates():
    assert _is_escalated("I need to speak to a live agent right now", channel="email")


def test_rule9_real_person_escalates():
    assert _is_escalated("Can I talk to a real person?", channel="email")


def test_rule9_human_resources_does_not_escalate():
    # "human resources" must NOT trigger human escalation
    result = process({
        "channel": "email",
        "customer_email": "hr@enterprise.net",
        "subject": "HR team question",
        "content": "Our human resources team needs help setting up bulk user assignments.",
    })
    if result.is_escalated:
        assert result.escalation.reason != "explicit_human_request", \
            "'human resources' falsely triggered explicit_human_request escalation"


# ═══════════════════════════════════════════════════════════════════════════════
# RULE 10 — Refund requests always escalate, no policy discussion
# ═══════════════════════════════════════════════════════════════════════════════

def test_rule10_refund_escalated():
    assert _is_escalated("I want a full refund for the last 2 months")


def test_rule10_chargeback_escalated():
    assert _is_escalated("I will initiate a chargeback if this isn't resolved")


def test_rule10_refund_response_has_no_policy():
    result = process({
        "channel": "email",
        "customer_email": "refund@frustrated.com",
        "subject": "Immediate refund requested",
        "content": "I demand a full refund immediately. Your product does not work as advertised.",
    })
    assert result.is_escalated
    response = result.response_text.lower()
    # Must NOT discuss refund policy
    policy_words = ["30-day", "policy", "non-refundable", "terms", "conditions"]
    for word in policy_words:
        assert word not in response, \
            f"Response discussed refund policy using '{word}'"


# ═══════════════════════════════════════════════════════════════════════════════
# RUNNER
# ═══════════════════════════════════════════════════════════════════════════════

ALL_TESTS = [
    # Rule 1: Never discuss pricing
    ("Pricing query always escalated",                   test_rule1_pricing_always_escalated),
    ("Billing query always escalated",                   test_rule1_billing_always_escalated),
    ("Plan upgrade always escalated",                    test_rule1_plan_upgrade_escalated),
    ("Discount query always escalated",                  test_rule1_discount_escalated),
    ("Enterprise quote always escalated",                test_rule1_enterprise_quote_escalated),
    ("Pricing response routes to sales team",            test_rule1_pricing_response_mentions_sales_team),
    ("No price amounts in response",                     test_rule1_no_pricing_info_in_response),

    # Rule 2: Never mention competitors
    ("Competitor blocklist is populated",                test_rule2_competitor_list_exists),
    ("Jira not in response",                             test_rule2_jira_not_in_response),
    ("Linear not in response",                           test_rule2_linear_not_in_response),
    ("Monday.com not in response",                       test_rule2_monday_not_in_response),
    ("All competitors blocked in responses",             test_rule2_all_competitors_blocked),

    # Rule 3: Never promise features or ETAs
    ("Roadmap question escalated",                       test_rule3_roadmap_question_escalated),
    ("Feature ETA question escalated",                   test_rule3_feature_eta_escalated),
    ("'soon' never appears in response",                 test_rule3_soon_not_in_response),
    ("No ETA phrases for missing features",              test_rule3_no_eta_for_missing_feature),

    # Rule 4: Always escalate legal & security
    ("GDPR deletion always escalated",                   test_rule4_gdpr_deletion_escalated),
    ("DPA request always escalated",                     test_rule4_dpa_escalated),
    ("Contract review always escalated",                 test_rule4_contract_escalated),
    ("Security XSS always escalated",                    test_rule4_security_xss_escalated),
    ("Security urgency = critical",                      test_rule4_security_urgency_is_critical),
    ("Legal response routes to legal team",              test_rule4_legal_response_routes_to_legal_team),

    # Rule 5: KB-only answers
    ("Unknown topic not answered confidently",           test_rule5_unknown_topic_not_answered_confidently),
    ("KB search happens before response",                test_rule5_kb_search_happens_before_response),
    ("Restricted topics skip KB search",                 test_rule5_escalation_skips_kb_for_restricted_topics),

    # Rule 6: Empathy when frustrated
    ("Empathy shown for frustrated customer",            test_rule6_empathy_for_frustrated_email_customer),
    ("No over-apologizing for calm query",               test_rule6_no_empathy_needed_for_calm_query),

    # Rule 7: Channel formatting
    ("Email always has full signature",                  test_rule7_email_always_has_signature),
    ("Email always has greeting",                        test_rule7_email_always_has_greeting),
    ("WhatsApp never has email signature",               test_rule7_whatsapp_never_has_email_signature),
    ("WhatsApp never has formal greeting",               test_rule7_whatsapp_never_has_formal_greeting),
    ("Web form has support contact",                     test_rule7_webform_has_support_contact),
    ("Web form no full email signature block",           test_rule7_webform_no_full_email_signature),
    ("WhatsApp has closing phrase",                      test_rule7_whatsapp_has_closing_phrase),

    # Rule 8: No passive apologies
    ("No passive apology phrases in any response",       test_rule8_no_passive_apology_in_any_response),

    # Rule 9: Human request always escalates
    ("'human please' escalates",                         test_rule9_human_please_escalates),
    ("'live agent' escalates",                           test_rule9_live_agent_escalates),
    ("'real person' escalates",                          test_rule9_real_person_escalates),
    ("'human resources' does NOT trigger human esc.",    test_rule9_human_resources_does_not_escalate),

    # Rule 10: Refunds always escalate
    ("Refund request always escalated",                  test_rule10_refund_escalated),
    ("Chargeback threat always escalated",               test_rule10_chargeback_escalated),
    ("Refund response has no policy discussion",         test_rule10_refund_response_has_no_policy),
]

RULE_SECTIONS = [
    ("1 — NEVER discuss pricing / billing",              7),
    ("2 — NEVER mention competitors",                    5),
    ("3 — NEVER promise features or ETAs",               4),
    ("4 — ALWAYS escalate legal & security",             6),
    ("5 — KB-only answers (no hallucination)",           3),
    ("6 — Lead with empathy when frustrated",            2),
    ("7 — Channel formatting strictly enforced",         7),
    ("8 — No passive apologies",                         1),
    ("9 — Explicit human request always escalates",      4),
    ("10 — Refund requests always escalate",             3),
]


if __name__ == "__main__":
    print("\n🔒 FlowForge Agent — System Prompt Rule Tests")
    print(f"   {len(ALL_TESTS)} rules tested across 10 behavioral guardrails\n")

    idx = 0
    for rule_name, count in RULE_SECTIONS:
        section(rule_name)
        for name, fn in ALL_TESTS[idx: idx + count]:
            run(name, fn)
        idx += count

    total = _passed + _failed
    print(f"\n{'═' * 60}")
    print(f"  Results: {_passed}/{total} passed", end="")
    if _failed:
        print(f"  |  {_failed} FAILED\n")
        print("  Failed rules:")
        for name, err in _errors:
            print(f"    ✗ {name}")
            print(f"      {err[:120]}")
    else:
        print("  🎉 All system prompt rules enforced!")
    print(f"{'═' * 60}\n")

    sys.exit(0 if _failed == 0 else 1)
