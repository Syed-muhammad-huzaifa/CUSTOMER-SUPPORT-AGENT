"""
whatsapp_channel.py

Adapts a raw Twilio WhatsApp webhook payload into agent loop format.
In production this hooks into the Twilio webhook endpoint.
"""


def adapt(raw: dict) -> dict:
    """
    Normalize Twilio WhatsApp webhook → agent loop format.

    Twilio payload shape:
        {
            "From": "whatsapp:+923331234567",
            "Body": "urgent!!! my entire project board disappeared",
        }

    Agent loop expected shape:
        {
            "channel": "whatsapp",
            "customer_phone": "+923331234567",
            "content": "urgent!!! my entire project board disappeared",
        }
    """
    # Already in agent format
    if "channel" in raw and raw["channel"] == "whatsapp":
        return raw

    # Twilio format — strip "whatsapp:" prefix
    from_field = raw.get("From", "")
    phone = from_field.replace("whatsapp:", "").strip()

    return {
        "channel": "whatsapp",
        "customer_phone": phone or raw.get("customer_phone", ""),
        "display_name": raw.get("ProfileName") or raw.get("display_name"),
        "content": raw.get("Body") or raw.get("content", ""),
    }
