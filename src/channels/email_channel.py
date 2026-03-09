"""
email_channel.py

Adapts a raw Gmail/email payload into the format expected by the agent loop.
In production this would hook into the Gmail API webhook.
"""


def adapt(raw: dict) -> dict:
    """
    Normalize field names from Gmail API format → agent loop format.

    Gmail API payload shape (simplified):
        {
            "From": "Julia <julia@devlabs.io>",
            "Subject": "How to create recurring tasks?",
            "Body": "Is there a built-in way...",
        }

    Agent loop expected shape:
        {
            "channel": "email",
            "customer_email": "julia@devlabs.io",
            "display_name": "Julia",
            "subject": "How to create recurring tasks?",
            "content": "Is there a built-in way...",
        }
    """
    # Accept both Gmail API format and direct format
    if "channel" in raw and raw["channel"] == "email":
        # Already in agent format — pass through
        return raw

    # Gmail API format translation
    from_field = raw.get("From", "")
    email, name = _parse_from(from_field)

    return {
        "channel": "email",
        "customer_email": email or raw.get("customer_email", ""),
        "display_name": name or raw.get("display_name"),
        "subject": raw.get("Subject") or raw.get("subject", ""),
        "content": raw.get("Body") or raw.get("content", ""),
    }


def _parse_from(from_field: str):
    """Parse 'Name <email@example.com>' → (email, name)."""
    import re
    match = re.match(r'^(.+?)\s*<(.+?)>$', from_field.strip())
    if match:
        return match.group(2).strip(), match.group(1).strip()
    # Plain email only
    if "@" in from_field:
        return from_field.strip(), None
    return None, None
