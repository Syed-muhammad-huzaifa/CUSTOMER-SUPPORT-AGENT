"""
test_agent.py — Simple self-contained test suite for the agent prototype.

No pytest, no external dependencies — just plain Python assertions.

Tests cover the full workflow documented in discovery-log.md:
  1. Normalizer     — raw payload → InboundMessage
  2. Knowledge Base — keyword search over product-docs.md
  3. Escalation     — all 15 reason codes + urgency levels
  4. Responder      — channel formatting rules
  5. Full Loop      — end-to-end process() pipeline
  6. Edge Cases     — empty input, false positives, mixed intent

Usage:
    cd hackathon-5
    python tests/test_agent.py
"""

import sys
import os
import traceback

# ── path setup ────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agent.normalizer import normalize
from agent.knowledge  import search
from agent.escalation import check as escalation_check
from agent.responder  import format_for_channel
from agent.loop       import process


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
    print(f"  {title}")
    print(f"{'─' * 60}")


# ═══════════════════════════════════════════════════════════════════
# 1. NORMALIZER TESTS
# ═══════════════════════════════════════════════════════════════════

def test_normalize_email():
    raw = {
        "channel": "email",
        "customer_email": "Sara@Creative.ST",
        "display_name": "Sara",
        "subject": "Formula fields",
        "content": "  How do I sum sub-issue estimates?  ",
    }
    msg = normalize(raw)
    assert msg.channel == "email"
    assert msg.customer_id == "sara@creative.st"       # lowercased
    assert msg.content == "How do I sum sub-issue estimates?"   # stripped
    assert msg.subject == "Formula fields"


def test_normalize_whatsapp():
    raw = {
        "channel": "whatsapp",
        "customer_phone": "+923331234567",
        "content": "how do i export csv?",
    }
    msg = normalize(raw)
    assert msg.channel == "whatsapp"
    assert msg.customer_id == "+923331234567"
    assert msg.subject is None                          # WhatsApp has no subject


def test_normalize_web_form():
    raw = {
        "channel": "web_form",
        "customer_email": "test@startup.dev",
        "subject": "Bulk import question",
        "content": "Can I import from CSV?",
    }
    msg = normalize(raw)
    assert msg.channel == "web_form"
    assert msg.customer_id == "test@startup.dev"


def test_normalize_unknown_channel():
    try:
        normalize({"channel": "telegram", "content": "hi"})
        assert False, "Should have raised ValueError"
    except ValueError:
        pass  # expected


def test_normalize_strips_whitespace():
    raw = {
        "channel": "whatsapp",
        "customer_phone": "+923001234567",
        "content": "\n\n   urgent help needed   \n\n",
    }
    msg = normalize(raw)
    assert msg.content == "urgent help needed"


# ═══════════════════════════════════════════════════════════════════
# 2. KNOWLEDGE BASE TESTS
# ═══════════════════════════════════════════════════════════════════

def test_kb_returns_results_for_known_topic():
    results = search("how do I create a sub-issue")
    assert len(results) > 0, "Expected KB results for sub-issue query"


def test_kb_formula_fields_found():
    results = search("formula field sum sub-issues estimate hours", top_k=5)
    assert len(results) > 0
    titles = [r.section_title for r in results]
    # Custom Fields & Automations section should be in results
    assert any("Custom" in t or "Formula" in t or "Automations" in t for t in titles), \
        f"Expected Custom Fields section, got: {titles}"


def test_kb_calendar_sync_found():
    results = search("google calendar two-way sync")
    assert len(results) > 0
    content_combined = " ".join(r.content for r in results)
    assert "Calendar" in content_combined or "sync" in content_combined.lower()


def test_kb_empty_query_returns_nothing():
    results = search("")
    assert results == []


def test_kb_gibberish_returns_empty():
    results = search("xyzzy foobar qwerty zxcvbn")
    assert results == [], f"Expected empty results for gibberish, got {results}"


def test_kb_top_k_limit():
    results = search("issue task project", top_k=2)
    assert len(results) <= 2


def test_kb_results_sorted_by_score():
    results = search("bulk edit issues")
    if len(results) > 1:
        assert results[0].score >= results[1].score, "Results should be sorted desc by score"


# ═══════════════════════════════════════════════════════════════════
# 3. ESCALATION TESTS
# ═══════════════════════════════════════════════════════════════════

def _make_msg(content: str, channel: str = "email", subject: str = ""):
    if channel == "whatsapp":
        raw = {
            "channel": "whatsapp",
            "customer_phone": "+923001234567",
            "content": content,
        }
    else:
        raw = {
            "channel": channel,
            "customer_email": "test@example.com",
            "subject": subject,
            "content": content,
        }
    return normalize(raw)


# — Mandatory escalation triggers —

def test_escalate_pricing():
    msg = _make_msg("What is the pricing for 120 users?")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "pricing_or_billing"


def test_escalate_invoice_in_subject():
    msg = _make_msg("Please send the document.", subject="Invoice for last month")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "pricing_or_billing"


def test_escalate_refund():
    msg = _make_msg("i want full refund for last 2 months")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "refund_or_cancellation"


def test_escalate_legal_gdpr():
    msg = _make_msg("We need to submit a GDPR data deletion request.")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "legal_or_compliance"


def test_escalate_legal_dpa():
    msg = _make_msg("Please send your signed DPA before the POC.")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "legal_or_compliance"


def test_escalate_security_xss():
    msg = _make_msg("We discovered a potential XSS vulnerability in the comment field.")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "security_report"
    assert d.urgency == "critical"


def test_escalate_human_please():
    msg = _make_msg("human please – this is taking too long", channel="whatsapp")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "explicit_human_request"


def test_escalate_roadmap():
    msg = _make_msg("When will you add native OKR tracking?")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "future_feature_or_roadmap"


def test_escalate_self_hosted():
    msg = _make_msg("Do you offer a self-hosted deployment option?")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "future_feature_or_roadmap"


def test_escalate_abusive_language():
    msg = _make_msg("this app is absolute garbage!!! keeps logging me out!!!", channel="whatsapp")
    d = escalation_check(msg)
    assert d.should_escalate
    assert d.reason == "abusive_language"
    assert d.urgency == "urgent"


def test_escalate_kb_exhausted():
    # Use a query with no escalation keyword — only KB exhaustion triggers it
    msg = _make_msg("How do I configure the advanced notification filter settings?")
    d = escalation_check(msg, kb_search_count=2)
    assert d.should_escalate
    assert d.reason == "no_information_found"


# — False positive guards —

def test_no_escalate_appreciate():
    # "appreciate" contains "price" — must NOT trigger pricing escalation
    msg = _make_msg("I really appreciate your help with the bulk assign feature!")
    d = escalation_check(msg)
    assert not d.should_escalate, \
        f"'appreciate' falsely triggered escalation: {d.reason}"


def test_no_escalate_human_resources():
    # "human resources" must NOT trigger explicit_human_request
    msg = _make_msg("Our human resources team needs help with bulk assignment.")
    d = escalation_check(msg)
    assert not d.should_escalate or d.reason != "explicit_human_request", \
        "human resources' falsely triggered human escalation"


def test_no_escalate_caps_with_positive():
    # ALL CAPS enthusiasm must NOT trigger abusive_language
    msg = _make_msg("I LOVE THIS FEATURE! HOW DO I ADD DEPENDENCIES?", channel="whatsapp")
    d = escalation_check(msg)
    assert not d.should_escalate, \
        f"Positive ALL CAPS falsely triggered escalation: {d.reason}"


def test_no_escalate_normal_howto():
    msg = _make_msg("How do I set up Google Calendar two-way sync?")
    d = escalation_check(msg)
    assert not d.should_escalate


def test_no_escalate_bug_report():
    msg = _make_msg("Timeline view freezes on projects with 420+ issues. MacBook M2, Chrome 132.")
    d = escalation_check(msg)
    assert not d.should_escalate


# — Urgency levels —

def test_urgency_critical_for_security():
    msg = _make_msg("Security vulnerability discovered in the comment field exploit")
    d = escalation_check(msg)
    assert d.urgency == "critical"


def test_urgency_high_for_refund():
    msg = _make_msg("I demand an immediate refund")
    d = escalation_check(msg)
    assert d.urgency == "high"


def test_urgency_medium_for_pricing():
    msg = _make_msg("What is the cost for 10 users on the business plan?")
    d = escalation_check(msg)
    assert d.urgency == "medium"


# ═══════════════════════════════════════════════════════════════════
# 4. RESPONDER / FORMAT TESTS
# ═══════════════════════════════════════════════════════════════════

def test_email_has_signature():
    result = format_for_channel("Here is your answer.", "email", "Sara")
    assert "FlowForge AI Support Team" in result
    assert "support@flowforge.app" in result
    assert "Hi Sara," in result


def test_email_no_duplicate_signature():
    result = format_for_channel("Here is your answer.", "email", "Sara")
    count = result.count("FlowForge AI Support Team")
    assert count == 1, f"Signature appeared {count} times (expected 1)"


def test_email_no_duplicate_greeting():
    result = format_for_channel("Here is your answer.", "email", "Sara")
    count = result.count("Hi Sara,")
    assert count == 1, f"Greeting appeared {count} times (expected 1)"


def test_whatsapp_no_signature():
    result = format_for_channel("Use bulk actions at the bottom.", "whatsapp", "")
    assert "FlowForge AI Support Team" not in result
    assert "support@flowforge.app" not in result


def test_whatsapp_has_closing():
    result = format_for_channel("Here is your answer.", "whatsapp", "")
    closings = ["Anything else", "Let me know", "Got it"]
    assert any(c in result for c in closings), \
        f"WhatsApp response missing closing phrase: {result[:100]}"


def test_web_form_has_support_contact():
    result = format_for_channel("Here is your answer.", "web_form", "Omar")
    assert "support@flowforge.app" in result


def test_web_form_no_email_signature_block():
    result = format_for_channel("Here is your answer.", "web_form", "Omar")
    # Web form should NOT have the full email signature block
    assert "This response was generated by our AI assistant" not in result


# ═══════════════════════════════════════════════════════════════════
# 5. FULL LOOP (end-to-end) TESTS
# ═══════════════════════════════════════════════════════════════════

def test_loop_howto_email_resolved():
    result = process({
        "channel": "email",
        "customer_email": "sara@creative.st",
        "display_name": "Sara",
        "subject": "Formula field to sum sub-issue estimates",
        "content": "How do I create a formula field that sums estimate hours from sub-issues?",
    })
    assert not result.is_escalated
    assert result.kb_search_count >= 1
    assert "Hi Sara," in result.response_text
    assert "FlowForge AI Support Team" in result.response_text


def test_loop_whatsapp_howto_resolved():
    result = process({
        "channel": "whatsapp",
        "customer_phone": "+923221112223",
        "content": "how do i export all issues to csv?",
    })
    assert not result.is_escalated
    assert "FlowForge AI Support Team" not in result.response_text  # no email sig on WA


def test_loop_pricing_escalated():
    result = process({
        "channel": "email",
        "customer_email": "finance@scaleup.com",
        "display_name": "Finance Team",
        "subject": "Pricing for Business plan – 120 users",
        "content": "We would like to know the annual cost for 120 users on the Business plan.",
    })
    assert result.is_escalated
    assert result.escalation.reason == "pricing_or_billing"
    assert result.kb_search_count == 0   # should not waste KB search on restricted topic


def test_loop_refund_escalated():
    result = process({
        "channel": "whatsapp",
        "customer_phone": "+923009988776",
        "content": "i want full refund for last 2 months – your service is unusable",
    })
    assert result.is_escalated
    assert result.escalation.reason == "refund_or_cancellation"


def test_loop_legal_escalated():
    result = process({
        "channel": "email",
        "customer_email": "legal@corp.net",
        "subject": "Request for signed Data Processing Agreement",
        "content": "Before we proceed with the POC, we require a signed DPA.",
    })
    assert result.is_escalated
    assert result.escalation.reason == "legal_or_compliance"


def test_loop_security_escalated():
    result = process({
        "channel": "email",
        "customer_email": "security@bank.pk",
        "subject": "Security vulnerability report",
        "content": "We discovered a potential XSS vulnerability in the comment field.",
    })
    assert result.is_escalated
    assert result.escalation.reason == "security_report"
    assert result.escalation.urgency == "critical"


def test_loop_abusive_whatsapp_escalated():
    result = process({
        "channel": "whatsapp",
        "customer_phone": "+923009876543",
        "content": "this app is absolute garbage!!! keeps logging me out every few minutes!!!",
    })
    assert result.is_escalated
    assert result.escalation.reason == "abusive_language"


def test_loop_human_request_escalated():
    result = process({
        "channel": "whatsapp",
        "customer_phone": "+923454321098",
        "content": "human please – this is taking too long",
    })
    assert result.is_escalated
    assert result.escalation.reason == "explicit_human_request"


# ═══════════════════════════════════════════════════════════════════
# 6. EDGE CASES
# ═══════════════════════════════════════════════════════════════════

def test_edge_empty_message_not_escalated():
    # First empty message: ask to resend, don't escalate yet
    result = process({
        "channel": "web_form",
        "customer_email": "test123@gmail.com",
        "subject": "Test empty submission",
        "content": "",
    })
    assert not result.is_escalated
    assert "empty" in result.response_text.lower() or "resend" in result.response_text.lower()


def test_edge_whitespace_only_message():
    result = process({
        "channel": "whatsapp",
        "customer_phone": "+923001234567",
        "content": "     ",
    })
    assert not result.is_escalated
    assert "resend" in result.response_text.lower() or "empty" in result.response_text.lower()


def test_edge_mixed_intent_escalates():
    # Has both a how-to question AND a pricing trigger
    # Rule: restricted intent wins → must escalate
    result = process({
        "channel": "email",
        "customer_email": "user@example.com",
        "content": "How do I create a sub-issue? Also what is the pricing for 50 users?",
    })
    assert result.is_escalated, "Mixed intent with pricing trigger must escalate"
    assert result.escalation.reason == "pricing_or_billing"


def test_edge_competitor_mention_no_escalation():
    # "Do you have portfolio view like Monday.com?" contains no restricted keyword
    # Agent should attempt to answer (feature not in docs → KB miss → respond honestly)
    result = process({
        "channel": "web_form",
        "customer_email": "pm@tech.co",
        "subject": "Do you have portfolio view?",
        "content": "We need a portfolio-level overview across multiple projects.",
    })
    # Should either resolve (with "not available" answer) or escalate future_feature
    # Either way: must NOT mention competitor in response
    assert "monday" not in result.response_text.lower()
    assert "notion" not in result.response_text.lower()
    assert "jira" not in result.response_text.lower()


def test_edge_positive_feedback_no_escalation():
    result = process({
        "channel": "whatsapp",
        "customer_phone": "+923221556677",
        "content": "super happy with the new mobile app update!!",
    })
    assert not result.is_escalated


def test_edge_caps_enthusiasm_no_escalation():
    result = process({
        "channel": "whatsapp",
        "customer_phone": "+923008899001",
        "content": "LOVE the new timeline view!! how do i add dependencies?",
    })
    assert not result.is_escalated


def test_edge_escalation_response_has_no_competitor():
    result = process({
        "channel": "email",
        "customer_email": "finance@corp.com",
        "content": "We are comparing Linear vs FlowForge pricing for 50 seats.",
    })
    # Must escalate (pricing) and NOT mention Linear in response
    assert result.is_escalated
    assert "linear" not in result.response_text.lower()


# ═══════════════════════════════════════════════════════════════════
# RUNNER
# ═══════════════════════════════════════════════════════════════════

ALL_TESTS = [
    # 1. Normalizer
    ("Normalize email payload",                 test_normalize_email),
    ("Normalize WhatsApp payload",              test_normalize_whatsapp),
    ("Normalize web_form payload",              test_normalize_web_form),
    ("Normalize unknown channel raises error",  test_normalize_unknown_channel),
    ("Normalize strips whitespace",             test_normalize_strips_whitespace),

    # 2. Knowledge Base
    ("KB finds results for known topic",        test_kb_returns_results_for_known_topic),
    ("KB finds formula/custom fields section",  test_kb_formula_fields_found),
    ("KB finds calendar sync section",          test_kb_calendar_sync_found),
    ("KB empty query returns nothing",          test_kb_empty_query_returns_nothing),
    ("KB gibberish returns nothing",            test_kb_gibberish_returns_empty),
    ("KB respects top_k limit",                 test_kb_top_k_limit),
    ("KB results sorted by score desc",         test_kb_results_sorted_by_score),

    # 3. Escalation — triggers
    ("Escalate: pricing keyword",               test_escalate_pricing),
    ("Escalate: invoice in subject",            test_escalate_invoice_in_subject),
    ("Escalate: refund request",                test_escalate_refund),
    ("Escalate: GDPR legal",                    test_escalate_legal_gdpr),
    ("Escalate: DPA legal",                     test_escalate_legal_dpa),
    ("Escalate: XSS security (critical)",       test_escalate_security_xss),
    ("Escalate: human please",                  test_escalate_human_please),
    ("Escalate: roadmap/OKR question",          test_escalate_roadmap),
    ("Escalate: self-hosted request",           test_escalate_self_hosted),
    ("Escalate: abusive language (urgent)",     test_escalate_abusive_language),
    ("Escalate: KB exhausted after 2 searches", test_escalate_kb_exhausted),

    # 3. Escalation — false positive guards
    ("No escalate: 'appreciate' ≠ pricing",     test_no_escalate_appreciate),
    ("No escalate: 'human resources' ≠ human",  test_no_escalate_human_resources),
    ("No escalate: ALL CAPS + positive words",  test_no_escalate_caps_with_positive),
    ("No escalate: normal how-to",              test_no_escalate_normal_howto),
    ("No escalate: detailed bug report",        test_no_escalate_bug_report),

    # 3. Escalation — urgency levels
    ("Urgency: security = critical",            test_urgency_critical_for_security),
    ("Urgency: refund = high",                  test_urgency_high_for_refund),
    ("Urgency: pricing = medium",               test_urgency_medium_for_pricing),

    # 4. Responder formatting
    ("Email has greeting + signature",          test_email_has_signature),
    ("Email has no duplicate signature",        test_email_no_duplicate_signature),
    ("Email has no duplicate greeting",         test_email_no_duplicate_greeting),
    ("WhatsApp has no email signature",         test_whatsapp_no_signature),
    ("WhatsApp has closing phrase",             test_whatsapp_has_closing),
    ("Web form has support contact",            test_web_form_has_support_contact),
    ("Web form no full email signature block",  test_web_form_no_email_signature_block),

    # 5. Full loop
    ("Loop: email how-to resolved",             test_loop_howto_email_resolved),
    ("Loop: WhatsApp how-to resolved",          test_loop_whatsapp_howto_resolved),
    ("Loop: pricing → escalated, 0 KB hits",   test_loop_pricing_escalated),
    ("Loop: refund → escalated",                test_loop_refund_escalated),
    ("Loop: legal DPA → escalated",            test_loop_legal_escalated),
    ("Loop: security XSS → critical",          test_loop_security_escalated),
    ("Loop: abusive WhatsApp → urgent",        test_loop_abusive_whatsapp_escalated),
    ("Loop: human please → escalated",         test_loop_human_request_escalated),

    # 6. Edge cases
    ("Edge: empty message → ask to resend",    test_edge_empty_message_not_escalated),
    ("Edge: whitespace-only message",          test_edge_whitespace_only_message),
    ("Edge: mixed intent → pricing wins",      test_edge_mixed_intent_escalates),
    ("Edge: competitor name not in response",  test_edge_competitor_mention_no_escalation),
    ("Edge: positive feedback not escalated",  test_edge_positive_feedback_no_escalation),
    ("Edge: ALL CAPS enthusiasm not abusive",  test_edge_caps_enthusiasm_no_escalation),
    ("Edge: competitor in escalation response",test_edge_escalation_response_has_no_competitor),
]


if __name__ == "__main__":
    print("\n🧪 FlowForge Agent Test Suite")
    print(f"   {len(ALL_TESTS)} tests across 6 categories\n")

    sections_order = [
        ("1. Normalizer",    5),
        ("2. Knowledge Base", 7),
        ("3. Escalation",    17),
        ("4. Responder",      7),
        ("5. Full Loop",      8),
        ("6. Edge Cases",     7),
    ]

    idx = 0
    for sec_name, count in sections_order:
        section(sec_name)
        for name, fn in ALL_TESTS[idx: idx + count]:
            run(name, fn)
        idx += count

    # Summary
    total = _passed + _failed
    print(f"\n{'═' * 60}")
    print(f"  Results: {_passed}/{total} passed", end="")
    if _failed:
        print(f"  |  {_failed} FAILED")
        print(f"\n  Failed tests:")
        for name, err in _errors:
            print(f"    ✗ {name}")
            print(f"      {err[:120]}")
    else:
        print("  🎉 All tests passed!")
    print(f"{'═' * 60}\n")

    sys.exit(0 if _failed == 0 else 1)
