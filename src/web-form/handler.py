"""
handler.py — Web Form channel handler.

Validates and adapts a web form submission into agent loop format.
In production this is called by the FastAPI POST /support/submit endpoint.
"""

from dataclasses import dataclass
from typing import Optional
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent.loop import process, ProcessResult


@dataclass
class WebFormSubmission:
    """Represents a validated web form submission."""
    name: str
    email: str
    subject: str
    message: str
    category: Optional[str] = None  # general | technical | billing | feedback | bug_report


class WebFormValidationError(Exception):
    pass


def validate(data: dict) -> WebFormSubmission:
    """
    Validate raw form data. Raises WebFormValidationError on failure.

    Required fields: name, email, subject, message
    """
    errors = []

    name    = (data.get("name") or "").strip()
    email   = (data.get("email") or "").strip().lower()
    subject = (data.get("subject") or "").strip()
    message = (data.get("message") or "").strip()
    category = (data.get("category") or "general").strip()

    if not name:
        errors.append("Name is required.")
    if not email or "@" not in email:
        errors.append("A valid email address is required.")
    if not subject:
        errors.append("Subject is required.")
    if not message:
        errors.append("Message cannot be empty.")

    if errors:
        raise WebFormValidationError(" | ".join(errors))

    return WebFormSubmission(
        name=name,
        email=email,
        subject=subject,
        message=message,
        category=category,
    )


def adapt(submission: WebFormSubmission) -> dict:
    """Convert validated submission → agent loop payload."""
    return {
        "channel": "web_form",
        "customer_email": submission.email,
        "display_name": submission.name,
        "subject": submission.subject,
        "content": submission.message,
    }


def handle(data: dict) -> ProcessResult:
    """
    Full web form handler pipeline:
      validate → adapt → process

    Parameters
    ----------
    data : raw dict from HTTP POST body

    Returns
    -------
    ProcessResult — caller reads result.response_text and result.is_escalated
    """
    submission = validate(data)
    payload    = adapt(submission)
    return process(payload)
