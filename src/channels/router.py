"""
router.py

Single entry point for ALL channels.
Detects channel type → adapts payload → hands off to agent loop.
"""

from .email_channel     import adapt as adapt_email
from .whatsapp_channel  import adapt as adapt_whatsapp

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent.loop import process, ProcessResult


def route(raw_payload: dict) -> ProcessResult:
    """
    Route a raw inbound payload through the correct channel adapter
    then through the core agent loop.

    Parameters
    ----------
    raw_payload : dict
        Must contain a 'channel' key: 'email' | 'whatsapp' | 'web_form'

    Returns
    -------
    ProcessResult with response_text ready to send.
    """
    channel = raw_payload.get("channel", "").lower().strip()

    if channel == "email":
        adapted = adapt_email(raw_payload)
    elif channel == "whatsapp":
        adapted = adapt_whatsapp(raw_payload)
    elif channel == "web_form":
        adapted = raw_payload       # web_form handler pre-adapts its own payload
    else:
        raise ValueError(f"Unknown channel: '{channel}'. Must be email | whatsapp | web_form")

    return process(adapted)
