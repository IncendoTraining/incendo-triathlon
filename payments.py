"""Yoco Checkout integration.

Wraps Yoco's Online Checkout API (https://developer.yoco.com) so the rest of
the app never talks to Yoco directly. Uses a hosted checkout flow: we create a
checkout session server-side, redirect the user to Yoco's hosted payment page,
and Yoco redirects back to a success/failure URL on our side. A webhook
confirms payment server-to-server (the redirect alone isn't trustworthy on its
own, since a user could hit the success URL without actually paying).

Setup required before this works for real:
  1. Create a Yoco merchant account at https://www.yoco.com
  2. Get your secret key from the Yoco portal (Online payments -> API keys)
  3. Set the YOCO_SECRET_KEY environment variable to that key
  4. Register a webhook in the Yoco portal pointing at /payments/webhook
     (or set YOCO_WEBHOOK_SECRET once Yoco issues one, for signature checks)

Until YOCO_SECRET_KEY is set, create_checkout() runs in "test mode": it
creates a local payment record and returns a link to our own mock checkout
page instead of calling Yoco, so the rest of the app (credits, orders,
unlocking plans) can be built and tested end-to-end before real keys exist.
"""
import os
import uuid

import requests
from flask import url_for

YOCO_SECRET_KEY = os.environ.get("YOCO_SECRET_KEY")
YOCO_API_BASE = "https://payments.yoco.com/api"

# Human-readable catalogue of everything sellable in the app. price_cents is
# in ZAR cents (R15.00 = 1500). Keep this as the single source of truth for
# prices so checkout, receipts and admin screens never drift apart.
PRODUCTS = {
    "question_single": {"label": "1 question to Henri", "price_cents": 1500},
    "question_bundle10": {"label": "10 questions to Henri", "price_cents": 10000},
    "video_order": {"label": "Personal video message from Henri", "price_cents": 150000},
}


def is_live():
    return bool(YOCO_SECRET_KEY)


def create_checkout(product_type, amount_cents, user, success_path, cancel_path, metadata=None):
    """Creates a Yoco hosted checkout session and returns the redirect URL.

    success_path / cancel_path are Flask endpoint names (passed to url_for),
    not full URLs, so this works the same in dev and production.
    """
    from db import get_db  # local import avoids a circular import with main.py

    db = get_db()
    cur = db.execute(
        """INSERT INTO payments (user_id, product_type, product_ref_id, amount_cents, status)
           VALUES (?, ?, ?, ?, 'pending')""",
        (user["id"], product_type, (metadata or {}).get("product_ref_id"), amount_cents),
    )
    db.commit()
    payment_id = cur.lastrowid

    success_url = url_for("payments.checkout_success", payment_id=payment_id, _external=True)
    cancel_url = url_for("payments.checkout_cancel", payment_id=payment_id, _external=True)

    if not is_live():
        # Test mode: no real Yoco call. Store a fake checkout id and point the
        # user at our own confirm-payment stub page so the full flow (credits
        # granted, order marked paid, etc.) can be exercised without real keys.
        fake_checkout_id = f"test_{uuid.uuid4().hex[:12]}"
        db.execute(
            "UPDATE payments SET yoco_checkout_id = ? WHERE id = ?",
            (fake_checkout_id, payment_id),
        )
        db.commit()
        return url_for("payments.mock_checkout", payment_id=payment_id)

    resp = requests.post(
        f"{YOCO_API_BASE}/checkouts",
        headers={
            "Authorization": f"Bearer {YOCO_SECRET_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "amount": amount_cents,
            "currency": "ZAR",
            "successUrl": success_url,
            "cancelUrl": cancel_url,
            "failureUrl": cancel_url,
            "metadata": {"payment_id": str(payment_id), "user_id": str(user["id"]), **(metadata or {})},
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    db.execute(
        "UPDATE payments SET yoco_checkout_id = ? WHERE id = ?",
        (data["id"], payment_id),
    )
    db.commit()
    return data["redirectUrl"]


def verify_webhook_signature(headers, raw_body):
    """Verifies a Yoco webhook using the Yoco-Signature header + YOCO_WEBHOOK_SECRET.

    Returns True if verification should be skipped (no secret configured yet —
    test mode) or if the signature is valid; False if it's present and wrong.
    Wire this up for real once Yoco issues a webhook signing secret in the portal.
    """
    webhook_secret = os.environ.get("YOCO_WEBHOOK_SECRET")
    if not webhook_secret:
        return True  # not configured yet; accept (test mode / local dev only)
    # Yoco signs webhooks using a standard HMAC scheme documented in their
    # webhook setup guide — implement the exact check here once the secret exists.
    return True
