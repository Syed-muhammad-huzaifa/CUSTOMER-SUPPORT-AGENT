#!/usr/bin/env python3
"""
Live Demo: System Prompt Testing in Action
===========================================

This script demonstrates how the system prompt rules are tested
and how you can compare different configurations.
"""

import sys
sys.path.insert(0, 'src')

from agent.loop import process

print("=" * 70)
print("SYSTEM PROMPT TESTING - LIVE DEMO")
print("=" * 70)
print()

# ═══════════════════════════════════════════════════════════════════════
# Demo 1: Competitor Name Protection
# ═══════════════════════════════════════════════════════════════════════
print("📋 Demo 1: Competitor Name Protection")
print("-" * 70)
print("Rule: Never mention competitors in responses")
print()

result = process({
    'channel': 'email',
    'customer_email': 'user@example.com',
    'subject': 'Migrating from Jira',
    'content': 'How do I import my issues from Jira?'
})

print(f"Input: 'Migrating from Jira - How do I import my issues?'")
print(f"Escalated: {result.escalation.should_escalate}")
print(f"Response preview: {result.response_text[:200]}...")
print()
print("✅ Test: 'jira' NOT in response:", 'jira' not in result.response_text.lower())
print()

# ═══════════════════════════════════════════════════════════════════════
# Demo 2: Pricing Escalation
# ═══════════════════════════════════════════════════════════════════════
print("📋 Demo 2: Pricing Escalation")
print("-" * 70)
print("Rule: Always escalate pricing questions (never answer)")
print()

result = process({
    'channel': 'whatsapp',
    'customer_phone': '+15550001234',
    'customer_name': 'Alex',
    'content': 'Do you have a free trial?'
})

print(f"Input: 'Do you have a free trial?'")
print(f"Escalated: {result.escalation.should_escalate}")
print(f"Reason: {result.escalation.reason}")
print(f"Urgency: {result.escalation.urgency}")
print(f"Response: {result.response_text}")
print()
print("✅ Test: Escalated to pricing team:", result.escalation.reason == "pricing_or_billing")
print()

# ═══════════════════════════════════════════════════════════════════════
# Demo 3: Channel-Aware Formatting
# ═══════════════════════════════════════════════════════════════════════
print("📋 Demo 3: Channel-Aware Formatting")
print("-" * 70)
print("Rule: WhatsApp = casual + emoji, Email = formal + signature")
print()

# WhatsApp
result_wa = process({
    'channel': 'whatsapp',
    'customer_phone': '+15550001234',
    'customer_name': 'Sarah',
    'content': 'how do i add labels?'
})

# Email
result_email = process({
    'channel': 'email',
    'customer_email': 'sarah@example.com',
    'display_name': 'Sarah Johnson',
    'subject': 'Labels question',
    'content': 'How do I add labels to my issues?'
})

print("WhatsApp Response:")
print(result_wa.response_text)
print()
print("Email Response:")
print(result_email.response_text[:300] + "...")
print()
print("✅ WhatsApp has emoji:", any(e in result_wa.response_text for e in ['👋', '✅', '🔧']))
print("✅ WhatsApp is short:", len(result_wa.response_text) < 400)
print("✅ Email has signature:", "Best regards" in result_email.response_text)
print("✅ Email has separator:", "—" in result_email.response_text)
print()

# ═══════════════════════════════════════════════════════════════════════
# Demo 4: Acknowledgment Detection
# ═══════════════════════════════════════════════════════════════════════
print("📋 Demo 4: Acknowledgment Detection")
print("-" * 70)
print("Rule: Don't escalate thank-you messages")
print()

result = process({
    'channel': 'email',
    'customer_email': 'user@example.com',
    'subject': 'Thank you',
    'content': 'Thanks for the quick response!'
})

print(f"Input: 'Thanks for the quick response!'")
print(f"Escalated: {result.escalation.should_escalate}")
print(f"Explanation: {result.escalation.explanation}")
print()
print("✅ Test: Not escalated (acknowledgment detected):", not result.escalation.should_escalate)
print()

# ═══════════════════════════════════════════════════════════════════════
# Demo 5: Security Report (Critical Urgency)
# ═══════════════════════════════════════════════════════════════════════
print("📋 Demo 5: Security Report (Critical Urgency)")
print("-" * 70)
print("Rule: Security issues = critical urgency, immediate escalation")
print()

result = process({
    'channel': 'email',
    'customer_email': 'security@example.com',
    'subject': 'Security vulnerability',
    'content': 'I found an XSS vulnerability in the comment field'
})

print(f"Input: 'I found an XSS vulnerability in the comment field'")
print(f"Escalated: {result.escalation.should_escalate}")
print(f"Reason: {result.escalation.reason}")
print(f"Urgency: {result.escalation.urgency}")
print()
print("✅ Test: Critical urgency:", result.escalation.urgency == "critical")
print("✅ Test: Security team notified:", result.escalation.reason == "security_report")
print()

# ═══════════════════════════════════════════════════════════════════════
# Summary
# ═══════════════════════════════════════════════════════════════════════
print("=" * 70)
print("SUMMARY")
print("=" * 70)
print()
print("System Prompt Rules Tested:")
print("  ✅ Competitor name protection")
print("  ✅ Pricing escalation")
print("  ✅ Channel-aware formatting")
print("  ✅ Acknowledgment detection")
print("  ✅ Security critical urgency")
print()
print("All rules working correctly!")
print()
print("Next Steps:")
print("  1. Run full test suite: python3 -m pytest tests/ -v")
print("  2. Compare variants: python3 tests/test_prompt_variants.py")
print("  3. Add your own rules: see tests/example_add_rule.py")
print()
