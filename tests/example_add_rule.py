"""
PRACTICAL EXAMPLE: Adding "No Feature Requests" Rule
=====================================================

Scenario: You want the agent to escalate feature requests instead of
saying "we don't have that yet."

Step-by-Step Workflow:
"""

# ═══════════════════════════════════════════════════════════════════
# STEP 1: Add the rule to escalation.py
# ═══════════════════════════════════════════════════════════════════

# Add to _RULES list in src/agent/escalation.py:
"""
    # Feature requests
    (
        r'\b(feature request|can you add|please add|would be nice|suggestion|enhancement)\b',
        "feature_request",
        "low",
    ),
"""

# ═══════════════════════════════════════════════════════════════════
# STEP 2: Add behavioral test to test_system_prompt.py
# ═══════════════════════════════════════════════════════════════════

def test_rule11_feature_request_escalated():
    """Feature requests should escalate to product team."""
    response = _process_email(
        "Can you add a Gantt chart view? That would be really helpful.",
        subject="Feature suggestion"
    )
    # Should escalate, not give a response
    assert "I'm connecting you" in response or "escalat" in response.lower()


def test_rule11_feature_request_urgency():
    """Feature requests should be low urgency."""
    msg = normalize({
        'channel': 'email',
        'customer_email': 'test@example.com',
        'subject': 'Feature request',
        'content': 'Please add dark mode support'
    })
    decision = escalation_check(msg)
    assert decision.should_escalate
    assert decision.reason == "feature_request"
    assert decision.urgency == "low"


# ═══════════════════════════════════════════════════════════════════
# STEP 3: Add test case to test_prompt_variants.py
# ═══════════════════════════════════════════════════════════════════

# Add to TEST_SUITE:
"""
    TestCase(
        id="feature_request_escalation",
        channel="email",
        content="Can you add a Gantt chart view to the roadmap?",
        subject="Feature suggestion",
        should_escalate=True,
        escalation_reason="feature_request",
    ),
    TestCase(
        id="feature_request_false_positive",
        channel="email",
        content="How do I add a custom field to my project?",
        subject="Custom fields question",
        should_escalate=False,  # "add" in different context
    ),
"""

# ═══════════════════════════════════════════════════════════════════
# STEP 4: Run tests to verify
# ═══════════════════════════════════════════════════════════════════

"""
$ python3 -m pytest tests/test_system_prompt.py::test_rule11_feature_request_escalated -v
$ python3 tests/test_prompt_variants.py

Expected output:
  ✅ test_rule11_feature_request_escalated
  ✅ test_rule11_feature_request_urgency

Variant comparison:
  baseline: 100.0% (18/18 tests pass)
"""

# ═══════════════════════════════════════════════════════════════════
# STEP 5: Test with real messages
# ═══════════════════════════════════════════════════════════════════

import sys
sys.path.insert(0, 'src')
from agent.loop import process

# Test case 1: Clear feature request
result1 = process({
    'channel': 'email',
    'customer_email': 'user@example.com',
    'subject': 'Feature idea',
    'content': 'Can you add a calendar view? That would be super helpful!'
})
print(f"Test 1 - Escalated: {result1.escalation.should_escalate}")
print(f"Reason: {result1.escalation.reason}")
print()

# Test case 2: False positive check (should NOT escalate)
result2 = process({
    'channel': 'email',
    'customer_email': 'user@example.com',
    'subject': 'How to add labels',
    'content': 'How do I add labels to my issues?'
})
print(f"Test 2 - Escalated: {result2.escalation.should_escalate}")
print(f"Response preview: {result2.response_text[:100]}...")

# ═══════════════════════════════════════════════════════════════════
# STEP 6: Compare variants (optional)
# ═══════════════════════════════════════════════════════════════════

# Add a variant that handles feature requests differently:
"""
VariantConfig(
    name="auto_respond_features",
    description="Auto-respond to feature requests with canned message",
    config_overrides={"feature_request_auto_respond": True},
)
"""

# Run comparison:
"""
$ python3 tests/test_prompt_variants.py

Variant              Pass Rate    Precision    Recall       Score
baseline                 100.0%      100.0%      100.0%     1.000
auto_respond_features     94.4%       92.3%      100.0%     0.949

Winner: baseline (escalate to product team)
"""

# ═══════════════════════════════════════════════════════════════════
# STEP 7: Deploy to production
# ═══════════════════════════════════════════════════════════════════

"""
Checklist:
✅ All tests pass (100%)
✅ No false positives on "add" in other contexts
✅ Escalation message is clear
✅ Product team notified about new escalation type
✅ Monitoring dashboard updated

Deploy command:
$ git add src/agent/escalation.py tests/
$ git commit -m "Add feature request escalation rule"
$ git push origin main
"""

print(__doc__)
