"""Flask routes for the Yoco payment flow: webhook, redirect handlers, and the
test-mode mock checkout page used whenever YOCO_SECRET_KEY isn't set yet.

Fulfilment (granting question credits, marking a video order paid, unlocking a
plan) happens in one place — `_fulfil(payment)` — called from both the webhook
(the trustworthy path, used once real Yoco keys are live) and the success
redirect (works immediately in test mode, and acts as a safety net once live
in case the webhook is slow to arrive).
"""
from datetime import datetime, timedelta, timezone

from flask import Blueprint, abort, flash, g, redirect, render_template_string, request, url_for

from auth import login_required
from db import get_db
from main import _pause_other_active_plans
from notifications import notify_paid_video_order
from payments import PRODUCTS, is_live, verify_webhook_signature

bp = Blueprint("payments", __name__, url_prefix="/payments")


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _fulfil(db, payment):
    """Grants whatever the payment was for. Idempotent: safe to call twice for
    the same payment (e.g. once from the redirect, once from the webhook)."""
    if payment["status"] == "successful":
        return  # already fulfilled

    db.execute(
        "UPDATE payments SET status = 'successful', completed_at = ? WHERE id = ?",
        (_now_iso(), payment["id"]),
    )

    if payment["product_type"] == "question_single":
        db.execute(
            """INSERT INTO question_credits (user_id, credits_remaining) VALUES (?, 1)
               ON CONFLICT(user_id) DO UPDATE SET credits_remaining = credits_remaining + 1""",
            (payment["user_id"],),
        )
    elif payment["product_type"] == "question_bundle10":
        db.execute(
            """INSERT INTO question_credits (user_id, credits_remaining) VALUES (?, 10)
               ON CONFLICT(user_id) DO UPDATE SET credits_remaining = credits_remaining + 10""",
            (payment["user_id"],),
        )
    elif payment["product_type"] == "video_order":
        due = (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
        db.execute(
            "UPDATE video_orders SET status = 'paid', paid_at = ?, due_at = ? WHERE id = ?",
            (_now_iso(), due, payment["product_ref_id"]),
        )
        order = db.execute(
            "SELECT * FROM video_orders WHERE id = ?", (payment["product_ref_id"],)
        ).fetchone()
        member = db.execute(
            "SELECT name FROM users WHERE id = ?", (payment["user_id"],)
        ).fetchone()
        if order and member:
            notify_paid_video_order(
                member["name"], order["occasion"], order["recipient_name"], order["message_brief"]
            )
    elif payment["product_type"] == "plan":
        plan = db.execute(
            "SELECT * FROM training_plans WHERE id = ?", (payment["product_ref_id"],)
        ).fetchone()
        if plan:
            started = _now_iso()
            expires = (
                datetime.now(timezone.utc)
                + timedelta(weeks=plan["duration_weeks"], days=14)  # + 2 week grace period
            ).strftime("%Y-%m-%d %H:%M:%S")
            db.execute(
                """INSERT INTO user_plans (user_id, plan_id, started_at, expires_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(user_id, plan_id) DO UPDATE SET
                       status = 'active', started_at = excluded.started_at, expires_at = excluded.expires_at""",
                (payment["user_id"], payment["product_ref_id"], started, expires),
            )
            # Only one plan drives a member's dashboard at a time; pause
            # whatever else was active (progress is kept, not deleted).
            _pause_other_active_plans(db, payment["user_id"], payment["product_ref_id"])

    db.commit()


@bp.route("/webhook", methods=("POST",))
def webhook():
    """Yoco calls this server-to-server once a payment succeeds. This is the
    trustworthy confirmation path — register this URL in the Yoco dashboard
    once you're live (https://developer.yoco.com/online/guides/webhooks)."""
    if not verify_webhook_signature(request.headers, request.get_data()):
        abort(400)

    payload = request.get_json(silent=True) or {}
    checkout_id = (payload.get("payload") or {}).get("id") or payload.get("id")
    event_type = payload.get("type", "")

    if checkout_id and "succeeded" in event_type:
        db = get_db()
        payment = db.execute(
            "SELECT * FROM payments WHERE yoco_checkout_id = ?", (checkout_id,)
        ).fetchone()
        if payment:
            _fulfil(db, payment)

    return ("", 200)


@bp.route("/success/<int:payment_id>")
@login_required
def checkout_success(payment_id):
    """Yoco (or the mock checkout, in test mode) redirects here after payment.
    Acts as a fast UI confirmation; the webhook is the source of truth once live."""
    db = get_db()
    payment = db.execute(
        "SELECT * FROM payments WHERE id = ? AND user_id = ?", (payment_id, g.user["id"])
    ).fetchone()
    if payment is None:
        abort(404)

    if payment["status"] != "successful":
        _fulfil(db, payment)

    if payment["product_type"] in ("question_single", "question_bundle10"):
        flash("Payment received — your question credits have been added.", "success")
        return redirect(url_for("main.ask_henri"))
    if payment["product_type"] == "video_order":
        flash("Payment received — Henri will have your video ready within 7 days.", "success")
        return redirect(url_for("main.profile"))
    if payment["product_type"] == "plan":
        flash("Payment received — your plan is now active on your dashboard.", "success")
        return redirect(url_for("main.plan_detail", plan_id=payment["product_ref_id"]))
    return redirect(url_for("main.dashboard"))


@bp.route("/cancel/<int:payment_id>")
@login_required
def checkout_cancel(payment_id):
    flash("Payment was not completed.", "error")
    return redirect(url_for("main.dashboard"))


@bp.route("/mock/<int:payment_id>", methods=("GET", "POST"))
@login_required
def mock_checkout(payment_id):
    """Only reachable when YOCO_SECRET_KEY isn't set. Stands in for Yoco's
    hosted payment page so the whole purchase flow can be built and tested
    before real Yoco keys exist. Remove/ignore once YOCO_SECRET_KEY is live —
    create_checkout() stops routing here automatically."""
    if is_live():
        abort(404)

    db = get_db()
    payment = db.execute(
        "SELECT * FROM payments WHERE id = ? AND user_id = ?", (payment_id, g.user["id"])
    ).fetchone()
    if payment is None:
        abort(404)

    if request.method == "POST":
        return redirect(url_for("payments.checkout_success", payment_id=payment_id))

    label = next((p["label"] for p in PRODUCTS.values() if True), "item")
    for key, p in PRODUCTS.items():
        if p["price_cents"] == payment["amount_cents"]:
            label = p["label"]
            break

    return render_template_string(
        """
        {% extends "base.html" %}
        {% block title %}Test checkout — INCENDO Training{% endblock %}
        {% block content %}
        <section class="page-head">
            <h1>Test checkout</h1>
            <p class="muted">YOCO_SECRET_KEY isn't configured yet, so this stand-in page lets you
            test the full purchase flow. Once a real Yoco key is set, users are sent to Yoco's
            actual hosted payment page instead of this screen.</p>
        </section>
        <div class="auth-form">
            <h1>{{ label }}</h1>
            <p class="muted">Amount: R{{ "%.2f"|format(amount_cents / 100) }}</p>
            <form method="post">
                <button type="submit" class="btn btn-primary btn-block">Simulate successful payment</button>
            </form>
            <p class="muted small" style="margin-top:16px;">
                <a href="{{ url_for('payments.checkout_cancel', payment_id=payment_id) }}">Cancel</a>
            </p>
        </div>
        {% endblock %}
        """,
        label=label,
        amount_cents=payment["amount_cents"],
        payment_id=payment_id,
    )
