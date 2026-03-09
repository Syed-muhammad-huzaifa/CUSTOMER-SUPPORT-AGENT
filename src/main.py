"""
main.py — Demo runner for the core customer interaction loop prototype.

Runs 6 representative tickets from sample-tickets.json through the loop
and prints the results. Covers: how-to, bug intake, escalation, WhatsApp,
web form, and edge cases.

Usage:
    cd src
    python main.py
"""

import sys
import os
import json

# ── path setup ────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

from channels.router import route

# ── demo tickets ──────────────────────────────────────────────────────────────

DEMO_TICKETS = [
    # 1. Email — how-to (documented feature)
    {
        "channel": "email",
        "customer_email": "sara@creative.st",
        "display_name": "Sara",
        "subject": "Formula field to sum sub-issue estimates",
        "content": (
            "Hi,\n\n"
            "I would like to create a custom field that automatically calculates "
            "the total estimate hours from all sub-issues. Is this possible with formulas?\n\n"
            "Thanks!"
        ),
    },

    # 2. WhatsApp — quick how-to (casual)
    {
        "channel": "whatsapp",
        "customer_phone": "+923221112223",
        "content": "how do i set up google calendar two-way sync?",
    },

    # 3. Email — pricing (immediate escalation)
    {
        "channel": "email",
        "customer_email": "finance@scaleup.com",
        "display_name": "Finance Team",
        "subject": "Pricing for Business plan – 120 users",
        "content": (
            "Hello,\n\n"
            "We would like to know the annual cost for 120 users on the Business plan.\n\n"
            "Best regards,\nFinance Team"
        ),
    },

    # 4. WhatsApp — angry / high negative sentiment (escalation)
    {
        "channel": "whatsapp",
        "customer_phone": "+923009876543",
        "content": "this app is absolute garbage!!! keeps logging me out every few minutes!!!",
    },

    # 5. Web Form — technical bug with repro steps
    {
        "channel": "web_form",
        "customer_email": "devops@midco.io",
        "display_name": "DevOps Team",
        "subject": "Timeline view freezes on large project",
        "message": (
            "When opening Timeline view on a project with 420+ issues, "
            "the app becomes completely unresponsive. "
            "Repro on MacBook Pro M2, Chrome 132, macOS 15.2."
        ),
    },

    # 6. Web Form — empty message (edge case)
    {
        "channel": "web_form",
        "customer_email": "test123@gmail.com",
        "display_name": "Test User",
        "subject": "Test empty submission",
        "message": "",
    },
]


# ── display helpers ───────────────────────────────────────────────────────────

_SEPARATOR = "=" * 70

def _header(n: int, ticket: dict) -> str:
    channel  = ticket.get("channel", "").upper()
    customer = (
        ticket.get("customer_email")
        or ticket.get("customer_phone")
        or "unknown"
    )
    subject = ticket.get("subject") or ticket.get("content", "")[:60]
    return (
        f"\n{_SEPARATOR}\n"
        f"  TICKET {n} | {channel} | {customer}\n"
        f"  {subject}\n"
        f"{_SEPARATOR}"
    )


def _print_result(result) -> None:
    status = "🚨 ESCALATED" if result.is_escalated else "✅ RESOLVED"
    print(f"\nStatus : {status}")

    if result.is_escalated:
        print(f"Reason : {result.escalation.reason}")
        print(f"Urgency: {result.escalation.urgency}")

    print(f"KB hits: {len(result.kb_results)} sections found in {result.kb_search_count} search(es)")
    print(f"\n--- Response ---\n{result.response_text}")


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    print("\n🚀 FlowForge Customer Success AI — Core Loop Demo")
    print(f"   Running {len(DEMO_TICKETS)} demo tickets...\n")

    for i, ticket in enumerate(DEMO_TICKETS, 1):
        print(_header(i, ticket))

        # Web form tickets use the handler which has its own validate step
        if ticket.get("channel") == "web_form":
            # Rename 'message' → 'content' so the router works uniformly
            adapted = {**ticket}
            if "message" in adapted:
                adapted["content"] = adapted.pop("message")
            result = route(adapted)
        else:
            result = route(ticket)

        _print_result(result)

    print(f"\n{_SEPARATOR}")
    print("  Demo complete.")
    print(_SEPARATOR)


if __name__ == "__main__":
    main()
