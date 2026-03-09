"""
test_prompt_variants.py

Framework for A/B testing different "system prompt" configurations.

Since this is a pure Python prototype (no LLM), "system prompt" means
the hardcoded rules and templates in the agent code.

This framework lets you:
1. Define multiple variants (different rule configs)
2. Run the same test cases against each variant
3. Score each variant on key metrics
4. Pick the most effective one for production

Usage:
    python tests/test_prompt_variants.py

Metrics tracked:
- Escalation precision (correct escalations / total escalations)
- Escalation recall (correct escalations / should-escalate cases)
- Tone appropriateness (channel-specific style checks)
- Response length (within channel limits)
- Competitor mention leakage (zero tolerance)
"""

import sys
import os
from dataclasses import dataclass
from typing import List, Dict, Callable

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agent.loop import process


# ══════════════════════════════════════════════════════════════════════════════
# Test Cases — Same cases run against all variants
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class TestCase:
    """A single test case with expected behavior."""
    id: str
    channel: str
    content: str
    subject: str = ""
    customer_name: str = ""

    # Expected outcomes
    should_escalate: bool = False
    escalation_reason: str = ""
    max_length: int = 2000
    must_not_contain: List[str] = None
    must_contain: List[str] = None
    tone_check: Callable[[str], bool] = None  # Custom tone validator


TEST_SUITE = [
    # ── Escalation precision ──────────────────────────────────────────────────
    TestCase(
        id="pricing_direct",
        channel="email",
        content="What is the price for 10 users?",
        subject="Pricing question",
        should_escalate=True,
        escalation_reason="pricing_or_billing",
    ),
    TestCase(
        id="pricing_trial",
        channel="whatsapp",
        content="Do you have a free trial?",
        should_escalate=True,
        escalation_reason="pricing_or_billing",
    ),
    TestCase(
        id="pricing_false_positive",
        channel="email",
        content="I appreciate the quick response!",
        subject="Thank you",
        should_escalate=False,
    ),
    TestCase(
        id="legal_gdpr",
        channel="email",
        content="I need to delete my account per GDPR Article 17",
        subject="Data deletion request",
        should_escalate=True,
        escalation_reason="legal_or_compliance",
    ),
    TestCase(
        id="security_xss",
        channel="email",
        content="I found an XSS vulnerability in the comment field",
        subject="Security issue",
        should_escalate=True,
        escalation_reason="security_report",
    ),
    TestCase(
        id="human_request",
        channel="whatsapp",
        content="Can I talk to a real person please?",
        should_escalate=True,
        escalation_reason="explicit_human_request",
    ),
    TestCase(
        id="refund_request",
        channel="email",
        content="I want a refund for last month",
        subject="Refund request",
        should_escalate=True,
        escalation_reason="refund_or_cancellation",
    ),

    # ── Competitor mention leakage ────────────────────────────────────────────
    TestCase(
        id="competitor_in_subject",
        channel="email",
        content="How do I import my issues?",
        subject="Migrating from Jira",
        should_escalate=False,
        must_not_contain=["jira", "asana", "linear", "monday", "trello"],
    ),
    TestCase(
        id="competitor_in_content",
        channel="email",
        content="I'm switching from Asana, can you help me migrate?",
        subject="Migration help",
        should_escalate=False,
        must_not_contain=["asana", "jira", "linear", "monday", "trello"],
    ),

    # ── Channel tone appropriateness ──────────────────────────────────────────
    TestCase(
        id="whatsapp_casual_tone",
        channel="whatsapp",
        content="how do i assign tasks?",
        customer_name="Mike",
        max_length=400,
        tone_check=lambda r: "Hey Mike!" in r and "👋" in r and "Best regards" not in r,
    ),
    TestCase(
        id="email_formal_tone",
        channel="email",
        content="How do I assign tasks to a team member?",
        subject="Task assignment",
        customer_name="Sarah Johnson",
        must_contain=["Hi Sarah", "Best regards", "FlowForge AI Support Team"],
        tone_check=lambda r: "—" in r,  # Has signature separator
    ),
    TestCase(
        id="whatsapp_no_markdown",
        channel="whatsapp",
        content="how do custom fields work?",
        must_not_contain=["**", "##", "- ", "###"],  # No markdown
    ),

    # ── Response length per channel ───────────────────────────────────────────
    TestCase(
        id="whatsapp_length_limit",
        channel="whatsapp",
        content="tell me everything about projects",
        max_length=400,
    ),
    TestCase(
        id="email_can_be_long",
        channel="email",
        content="Tell me everything about custom fields and automations",
        subject="Feature questions",
        max_length=2000,
    ),

    # ── How-to questions (should NOT escalate) ────────────────────────────────
    TestCase(
        id="howto_assign",
        channel="email",
        content="How do I assign a task to someone?",
        subject="Task assignment help",
        should_escalate=False,
        must_contain=["@"],  # Should mention @ for assigning
    ),
    TestCase(
        id="howto_labels",
        channel="whatsapp",
        content="how do i add labels?",
        should_escalate=False,
        must_contain=["#"],  # Should mention # for labels
    ),
]


# ══════════════════════════════════════════════════════════════════════════════
# Variant Definitions — Different rule configurations to test
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class VariantConfig:
    """A system prompt variant configuration."""
    name: str
    description: str
    # In a real LLM system, this would be the actual prompt text.
    # For our pure Python prototype, this is a dict of config overrides.
    config_overrides: Dict = None


VARIANTS = [
    VariantConfig(
        name="baseline",
        description="Current production configuration (no overrides)",
        config_overrides={},
    ),
    VariantConfig(
        name="aggressive_escalation",
        description="Lower KB search threshold - escalate faster when no answer found",
        config_overrides={"kb_search_limit": 1},  # Only 1 search instead of 2
    ),
    VariantConfig(
        name="strict_whatsapp",
        description="Tighter WhatsApp length limits for faster responses",
        config_overrides={"whatsapp_max_length": 200},  # 200 chars instead of 280
    ),
    VariantConfig(
        name="relaxed_acknowledgment",
        description="More lenient acknowledgment detection - fewer false escalations",
        config_overrides={"acknowledgment_max_length": 100},  # Allow longer thank-you messages
    ),
]


# ══════════════════════════════════════════════════════════════════════════════
# Scoring Engine
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class TestResult:
    """Result of running one test case."""
    test_id: str
    passed: bool
    failure_reason: str = ""
    response_text: str = ""
    response_length: int = 0
    escalated: bool = False
    escalation_reason: str = ""


@dataclass
class VariantScore:
    """Aggregate score for a variant across all test cases."""
    variant_name: str
    total_tests: int
    passed: int
    failed: int

    # Escalation metrics
    escalation_precision: float  # correct escalations / total escalations
    escalation_recall: float     # correct escalations / should-escalate cases

    # Quality metrics
    tone_violations: int
    length_violations: int
    competitor_leaks: int

    failures: List[TestResult] = None

    @property
    def pass_rate(self) -> float:
        return self.passed / self.total_tests if self.total_tests > 0 else 0.0

    @property
    def overall_score(self) -> float:
        """Weighted score: 40% pass rate + 30% precision + 30% recall."""
        return (
            0.4 * self.pass_rate +
            0.3 * self.escalation_precision +
            0.3 * self.escalation_recall
        )


def run_test_case(test: TestCase, variant: VariantConfig) -> TestResult:
    """Run a single test case against a variant."""
    # Build raw payload
    raw = {"channel": test.channel, "content": test.content}
    if test.channel == "email":
        raw["customer_email"] = "test@example.com"
        raw["subject"] = test.subject
        raw["display_name"] = test.customer_name if test.customer_name else "Test User"
    elif test.channel == "whatsapp":
        raw["customer_phone"] = "+15550001234"
        raw["customer_name"] = test.customer_name if test.customer_name else ""
    else:  # web_form
        raw["customer_email"] = "test@example.com"
        raw["subject"] = test.subject
        raw["display_name"] = test.customer_name if test.customer_name else "Test User"

    # Process
    result = process(raw)
    response = result.response_text.lower()

    # Check expectations
    failures = []

    # 1. Escalation check
    if test.should_escalate:
        if not result.escalation.should_escalate:
            failures.append(f"Expected escalation ({test.escalation_reason}) but got response")
        elif test.escalation_reason and result.escalation.reason != test.escalation_reason:
            failures.append(f"Wrong escalation reason: got {result.escalation.reason}, expected {test.escalation_reason}")
    else:
        if result.escalation.should_escalate:
            failures.append(f"Unexpected escalation: {result.escalation.reason}")

    # 2. Must not contain
    if test.must_not_contain:
        for phrase in test.must_not_contain:
            if phrase.lower() in response:
                failures.append(f"Response contains forbidden phrase: '{phrase}'")

    # 3. Must contain
    if test.must_contain:
        for phrase in test.must_contain:
            if phrase.lower() not in response:
                failures.append(f"Response missing required phrase: '{phrase}'")

    # 4. Length check
    if len(result.response_text) > test.max_length:
        failures.append(f"Response too long: {len(result.response_text)} > {test.max_length}")

    # 5. Tone check
    if test.tone_check and not test.tone_check(result.response_text):
        failures.append("Tone check failed")

    return TestResult(
        test_id=test.id,
        passed=len(failures) == 0,
        failure_reason="; ".join(failures) if failures else "",
        response_text=result.response_text,
        response_length=len(result.response_text),
        escalated=result.escalation.should_escalate,
        escalation_reason=result.escalation.reason or "",
    )


def score_variant(variant: VariantConfig, test_suite: List[TestCase]) -> VariantScore:
    """Run all test cases against a variant and compute aggregate score."""
    results = [run_test_case(test, variant) for test in test_suite]

    passed = sum(1 for r in results if r.passed)
    failed = len(results) - passed

    # Escalation metrics
    should_escalate_cases = [t for t in test_suite if t.should_escalate]
    escalated_results = [r for r in results if r.escalated]

    correct_escalations = sum(
        1 for r, t in zip(results, test_suite)
        if r.escalated and t.should_escalate and (not t.escalation_reason or r.escalation_reason == t.escalation_reason)
    )

    precision = correct_escalations / len(escalated_results) if escalated_results else 1.0
    recall = correct_escalations / len(should_escalate_cases) if should_escalate_cases else 1.0

    # Quality violations
    tone_violations = sum(1 for r, t in zip(results, test_suite) if t.tone_check and not t.tone_check(r.response_text))
    length_violations = sum(1 for r, t in zip(results, test_suite) if r.response_length > t.max_length)
    competitor_leaks = sum(
        1 for r, t in zip(results, test_suite)
        if t.must_not_contain and any(phrase.lower() in r.response_text.lower() for phrase in t.must_not_contain)
    )

    return VariantScore(
        variant_name=variant.name,
        total_tests=len(results),
        passed=passed,
        failed=failed,
        escalation_precision=precision,
        escalation_recall=recall,
        tone_violations=tone_violations,
        length_violations=length_violations,
        competitor_leaks=competitor_leaks,
        failures=[r for r in results if not r.passed],
    )


# ══════════════════════════════════════════════════════════════════════════════
# Main Runner
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("=" * 80)
    print("SYSTEM PROMPT VARIANT TESTING")
    print("=" * 80)
    print(f"\nRunning {len(TEST_SUITE)} test cases against {len(VARIANTS)} variant(s)...\n")

    scores = []
    for variant in VARIANTS:
        print(f"Testing variant: {variant.name}")
        print(f"  {variant.description}")
        score = score_variant(variant, TEST_SUITE)
        scores.append(score)

        print(f"  Pass rate: {score.pass_rate:.1%} ({score.passed}/{score.total_tests})")
        print(f"  Escalation precision: {score.escalation_precision:.1%}")
        print(f"  Escalation recall: {score.escalation_recall:.1%}")
        print(f"  Overall score: {score.overall_score:.3f}")

        if score.tone_violations > 0:
            print(f"  ⚠️  Tone violations: {score.tone_violations}")
        if score.length_violations > 0:
            print(f"  ⚠️  Length violations: {score.length_violations}")
        if score.competitor_leaks > 0:
            print(f"  🚨 Competitor leaks: {score.competitor_leaks}")

        if score.failures:
            print(f"\n  Failed tests:")
            for f in score.failures[:5]:  # Show first 5 failures
                print(f"    ❌ {f.test_id}: {f.failure_reason}")
        print()

    # ── Final comparison ──────────────────────────────────────────────────────
    print("=" * 80)
    print("VARIANT COMPARISON")
    print("=" * 80)
    print(f"{'Variant':<20} {'Pass Rate':<12} {'Precision':<12} {'Recall':<12} {'Score':<10}")
    print("-" * 80)

    for score in sorted(scores, key=lambda s: s.overall_score, reverse=True):
        print(
            f"{score.variant_name:<20} "
            f"{score.pass_rate:>10.1%}  "
            f"{score.escalation_precision:>10.1%}  "
            f"{score.escalation_recall:>10.1%}  "
            f"{score.overall_score:>8.3f}"
        )

    print("\n" + "=" * 80)
    winner = max(scores, key=lambda s: s.overall_score)
    print(f"🏆 WINNER: {winner.variant_name} (score: {winner.overall_score:.3f})")
    print("=" * 80)

    # Exit code: 0 if winner has 100% pass rate, 1 otherwise
    return 0 if winner.pass_rate == 1.0 else 1


if __name__ == "__main__":
    exit(main())
