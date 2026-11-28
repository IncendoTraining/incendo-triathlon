"""Internal email alerts to Henri: "you've got a new question" / "you've got
a paid video request". These are separate from anything members see — the
member-facing coaching contact address (COACH_EMAIL in main.py) is unchanged.

Uses Resend (https://resend.com) — a simple HTTP API, no SMTP setup needed.
Picked over Gmail/SMTP because app-password restrictions make that fragile
in a server environment, and over heavier providers (SendGrid, Mailgun)
because Resend's free tier (3,000 emails/month) comfortably covers this
app's notification volume with the least setup.

Setup required before this sends anything for real:
  1. Create a free account at https://resend.com
  2. Verify a sending domain (or use their shared onboarding domain for
     testing: onboarding@resend.dev) under Domains in the dashboard
  3. Create an API key under API Keys
  4. Set the RESEND_API_KEY environment variable to that key
  5. Set NOTIFY_FROM_EMAIL to a verified sender address on your domain
     (e.g. notifications@incendotraining.com) once a domain is verified —
     until then the default below (onboarding@resend.dev) works for testing
     but Resend restricts it to sending only to the account's own signup
     address, so real delivery to henri@henrischoeman.com needs a verified
     domain

Until RESEND_API_KEY is set, send_notification() logs what it would have
sent and returns without erroring — so the rest of the app (asking a
question, ordering a video) keeps working normally even before email is
configured, exactly like Yoco's test-mode pattern in payments.py.
"""
import logging
import os

import requests

RESEND_API_KEY = os.environ.get("RESEND_API_KEY")
RESEND_API_BASE = "https://api.resend.com"

# Where Henri gets notified — not shown to members anywhere.
NOTIFY_TO_EMAIL = os.environ.get("NOTIFY_TO_EMAIL", "henri@henrischoeman.com")
NOTIFY_FROM_EMAIL = os.environ.get("NOTIFY_FROM_EMAIL", "onboarding@resend.dev")

logger = logging.getLogger(__name__)


def send_notification(subject, body_text):
    """Sends a plain-text internal notification email. Fails safe: logs and
    returns on any error (missing key, network issue, bad response) rather
    than raising, so a flaky email provider can never break the member-facing
    action (asking a question, ordering a video) that triggered it."""
    if not RESEND_API_KEY:
        logger.info("Email not configured (RESEND_API_KEY unset) — would have sent: %s", subject)
        return False

    try:
        resp = requests.post(
            f"{RESEND_API_BASE}/emails",
            headers={"Authorization": f"Bearer {RESEND_API_KEY}"},
            json={
                "from": NOTIFY_FROM_EMAIL,
                "to": [NOTIFY_TO_EMAIL],
                "subject": subject,
                "text": body_text,
            },
            timeout=10,
        )
        if resp.status_code >= 400:
            logger.warning("Notification email failed (%s): %s", resp.status_code, resp.text[:500])
            return False
        return True
    except requests.RequestException as e:
        logger.warning("Notification email failed to send: %s", e)
        return False


def notify_new_question(member_name, topic, question_text):
    send_notification(
        subject=f"New Ask Henri question — {topic}",
        body_text=(
            f"{member_name} asked a new question (topic: {topic}):\n\n"
            f"{question_text}\n\n"
            f"Reply from the Coach Inbox in the app."
        ),
    )


def notify_paid_video_order(member_name, occasion, recipient_name, message_brief):
    for_line = f"For: {recipient_name}\n" if recipient_name else ""
    send_notification(
        subject=f"New paid video request — {occasion}",
        body_text=(
            f"{member_name} just paid for a personal video message.\n\n"
            f"Occasion: {occasion}\n"
            f"{for_line}"
            f"Brief: {message_brief}\n\n"
            f"Due within 7 days. See it in Video Orders in the app."
        ),
    )
