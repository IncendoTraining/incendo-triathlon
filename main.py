import json
import os
import re
from datetime import datetime, timedelta, timezone

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from markupsafe import Markup

from auth import coach_required, login_required
from db import get_db
from notifications import notify_new_question
from payments import PRODUCTS, create_checkout

bp = Blueprint("main", __name__)

# Pre-loaded topics members choose from when asking Henri a question or
# requesting a personal video — keeps both forms quick to fill in and keeps
# each question/request focused on one thing.
QUESTION_TOPICS = ["Training sessions", "Race prep", "Nutrition", "Recovery", "Mindset", "Equipment"]
QUESTION_MAX_LENGTH = 280

VIDEO_OCCASIONS = [
    "Birthday wish",
    "Birthday gift for someone else",
    "Motivational message for my next race",
    "Fan message",
    "Advice or tips",
]
VIDEO_MESSAGE_MAX_LENGTH = 400
VIDEO_PRICE_CENTS = PRODUCTS["video_order"]["price_cents"]

COACH_EMAIL = "info@incendocoaching.com"

# The Learn page shows an embedded feed of the INCENDO Training YouTube
# channel's uploads (auto-updates with every new upload — no manual link
# entry needed, unlike individual tip videos below). This is the real
# channel's ID (youtube.com/channel/UCuT2riMNl5umfhHJHIZk9sw, handle
# @INCENDOtriathlon) — override via the YOUTUBE_CHANNEL_ID env var if it
# ever changes. The channel has no uploads yet, so the embed will show
# empty until Henri posts a first video — nothing else needs to change
# here when that happens.
YOUTUBE_CHANNEL_ID = os.environ.get("YOUTUBE_CHANNEL_ID", "UCuT2riMNl5umfhHJHIZk9sw")


def _now():
    return datetime.now(timezone.utc)


def _now_iso():
    return _now().strftime("%Y-%m-%d %H:%M:%S")


def _safe_next_url(next_url):
    """Only redirect to a same-site relative path (e.g. "/plans/3#week-2").
    The "next" value comes from a hidden form field, so without this check a
    crafted form could redirect a member to an attacker's site after they
    mark a session complete — a classic open-redirect."""
    if not next_url:
        return None
    if next_url.startswith("//") or ":" in next_url.split("/", 1)[0]:
        return None  # protocol-relative ("//evil.com") or scheme-qualified
    if not next_url.startswith("/"):
        return None
    return next_url


def _parse_db_datetime(value):
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)


def get_question_credits(db, user_id):
    row = db.execute(
        "SELECT * FROM question_credits WHERE user_id = ?", (user_id,)
    ).fetchone()
    if row is None:
        db.execute(
            "INSERT INTO question_credits (user_id, free_question_used, credits_remaining) VALUES (?, 0, 0)",
            (user_id,),
        )
        db.commit()
        row = db.execute("SELECT * FROM question_credits WHERE user_id = ?", (user_id,)).fetchone()
    return row


@bp.route("/")
def index():
    if g.user:
        return redirect(url_for("main.dashboard"))
    return render_template("index.html")


def _expire_stale_plans(db, user_id):
    """Flips any of this user's plans whose grace period has passed to 'expired'.
    Runs on every dashboard/plan-detail load rather than on a schedule — cheap,
    and keeps status correct without needing a background job."""
    db.execute(
        """UPDATE user_plans SET status = 'expired'
           WHERE user_id = ? AND status = 'active' AND expires_at IS NOT NULL AND expires_at < ?""",
        (user_id, _now_iso()),
    )
    db.commit()


def _pause_other_active_plans(db, user_id, keep_plan_id):
    """Only one plan should drive a member's daily training at a time — running
    two plans' sessions in parallel is confusing and not something a real
    beginner should be doing. Whenever a plan is (re)activated, any other plan
    this user still has marked 'active' is set to 'paused' instead. Paused
    plans are not deleted: progress and history are kept, they still show in
    the member's profile, and the member can reactivate one later by adding it
    again (which pauses whichever plan was active at that point)."""
    db.execute(
        """UPDATE user_plans SET status = 'paused'
           WHERE user_id = ? AND plan_id != ? AND status = 'active'""",
        (user_id, keep_plan_id),
    )


def _todays_workout(db, plan_id, started_at):
    """Maps 'today' to a day of the plan counting from the user's activation
    date (started_at), independent of which calendar weekday it is — day 1 is
    whatever day the user activated the plan on."""
    started = _parse_db_datetime(started_at)
    if started is None:
        return None
    days_elapsed = (_now().date() - started.date()).days
    if days_elapsed < 0:
        return None
    week_number = (days_elapsed // 7) + 1
    day_of_week = (days_elapsed % 7) + 1  # 1=first day of the plan ... 7=seventh

    week = db.execute(
        "SELECT * FROM plan_weeks WHERE plan_id = ? AND week_number = ?",
        (plan_id, week_number),
    ).fetchone()
    if week is None:
        return None  # plan is shorter than days_elapsed implies (e.g. finished)

    workout = db.execute(
        """SELECT w.*,
               EXISTS(SELECT 1 FROM workout_logs wl WHERE wl.workout_id = w.id AND wl.user_id = ?) AS done
           FROM workouts w WHERE w.week_id = ? ORDER BY w.sort_order LIMIT 1""",
        (g.user["id"], week["id"]),
    ).fetchall()
    # day_of_week in workouts is 1=Mon..7=Sun (fixed calendar meaning), but "today's
    # session" here means "day N since activation" — so filter by position within
    # the week's workouts ordered by day_of_week, not by literal day_of_week value.
    all_week_workouts = db.execute(
        "SELECT w.*, EXISTS(SELECT 1 FROM workout_logs wl WHERE wl.workout_id = w.id AND wl.user_id = ?) AS done "
        "FROM workouts w WHERE w.week_id = ? ORDER BY w.day_of_week, w.sort_order",
        (g.user["id"], week["id"]),
    ).fetchall()
    if day_of_week <= len(all_week_workouts):
        return {"week": week, "workout": all_week_workouts[day_of_week - 1], "week_number": week_number}
    return None


def _rotating_daily_tips(db, count=3):
    """Picks `count` tips for the dashboard's "Latest from Learn" section,
    rotating to a different set once per calendar day rather than always
    showing the same newest tips. The selection is the same for every member
    on a given day (seeded by today's date, not per-user), and wraps around
    the full tips list once it's been exhausted, so this keeps working
    sensibly whether there are 3 tips or 300."""
    all_tips = db.execute("SELECT * FROM tips ORDER BY created_at DESC").fetchall()
    if not all_tips:
        return []
    if len(all_tips) <= count:
        return all_tips
    days_since_epoch = (datetime.now(timezone.utc).date() - datetime(1970, 1, 1).date()).days
    start = (days_since_epoch * count) % len(all_tips)
    return [all_tips[(start + i) % len(all_tips)] for i in range(count)]


@bp.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    _expire_stale_plans(db, g.user["id"])

    my_plans = db.execute(
        """
        SELECT tp.*, up.status, up.started_at, up.expires_at,
            (SELECT COUNT(*) FROM workouts w JOIN plan_weeks pw ON w.week_id = pw.id WHERE pw.plan_id = tp.id) AS total_workouts,
            (SELECT COUNT(*) FROM workout_logs wl
                JOIN workouts w ON wl.workout_id = w.id
                JOIN plan_weeks pw ON w.week_id = pw.id
                WHERE pw.plan_id = tp.id AND wl.user_id = ?) AS completed_workouts
        FROM user_plans up
        JOIN training_plans tp ON up.plan_id = tp.id
        WHERE up.user_id = ? AND up.status = 'active'
        ORDER BY up.started_at DESC
        """,
        (g.user["id"], g.user["id"]),
    ).fetchall()

    # "Today's session" card: there should only ever be one plan with
    # status='active' at a time (enforced on activation), but guard with
    # ORDER BY + take the first just in case.
    today_entry = None
    if my_plans:
        latest = my_plans[0]
        result = _todays_workout(db, latest["id"], latest["started_at"])
        if result:
            today_entry = {"plan": latest, **result}

    recent_tips = _rotating_daily_tips(db, count=3)

    credits = get_question_credits(db, g.user["id"])

    return render_template(
        "dashboard.html",
        my_plans=my_plans,
        recent_tips=recent_tips,
        today_entry=today_entry,
        credits=credits,
        coach_email=COACH_EMAIL,
    )


@bp.route("/plans")
@login_required
def plan_library():
    db = get_db()
    _expire_stale_plans(db, g.user["id"])
    plans = db.execute(
        """
        SELECT tp.*, up.status AS user_status, up.expires_at AS user_expires_at,
            EXISTS(SELECT 1 FROM user_plans up2 WHERE up2.plan_id = tp.id AND up2.user_id = ? AND up2.status != 'expired') AS added
        FROM training_plans tp
        LEFT JOIN user_plans up ON up.plan_id = tp.id AND up.user_id = ?
        ORDER BY tp.is_starter_plan DESC, tp.created_at DESC
        """,
        (g.user["id"], g.user["id"]),
    ).fetchall()
    return render_template("plans/library.html", plans=plans)


def _plan_included_list(plan, weeks_count):
    """Builds a generic 'what's included' bullet list from the plan's own
    structure — no extra schema needed, and it stays accurate automatically
    as duration/content changes."""
    items = [
        f"{plan['duration_weeks']} weeks of structured {plan['discipline']} training",
        "Day-by-day sessions with full session details and coach's cues",
        "Weekly nutrition, recovery and coaching-lesson notes",
        "Progress tracking — check off every session as you complete it",
        "Add personal notes to any session",
        "Access to Henri's training tips library",
    ]
    return items


def _sample_weeks_for_plan(db, plan_id, weeks):
    """Picks up to 2 weeks to show as a free sample on the purchase page:
    week 1 plus a representative peak-phase week (roughly two-thirds through
    the plan), so a prospective buyer sees both the easy start and what the
    harder training actually looks like."""
    if not weeks:
        return []
    if len(weeks) == 1:
        return [weeks[0]]
    peak_index = min(len(weeks) - 1, max(1, (len(weeks) * 2) // 3))
    sample = [weeks[0]]
    if weeks[peak_index]["id"] != weeks[0]["id"]:
        sample.append(weeks[peak_index])
    return sample


@bp.route("/plans/<int:plan_id>")
@login_required
def plan_detail(plan_id):
    db = get_db()
    _expire_stale_plans(db, g.user["id"])
    plan = db.execute("SELECT * FROM training_plans WHERE id = ?", (plan_id,)).fetchone()
    if plan is None:
        abort(404)

    added = db.execute(
        "SELECT * FROM user_plans WHERE user_id = ? AND plan_id = ?", (g.user["id"], plan_id)
    ).fetchone()

    has_access = bool(added) and added["status"] != "expired"
    is_expired = bool(added) and added["status"] == "expired"

    effort_guide = json.loads(plan["effort_guide"]) if plan["effort_guide"] else None

    def split_lines(text):
        return [line.strip() for line in text.split("\n") if line.strip()] if text else []

    all_weeks = db.execute(
        "SELECT * FROM plan_weeks WHERE plan_id = ? ORDER BY week_number", (plan_id,)
    ).fetchall()

    if not has_access:
        # Not purchased/added (or access has lapsed): show the plan's intro
        # content, a "what's included" / "who it's for" rundown, and a free
        # 2-week sample — but never the full week-by-week programme.
        sample_weeks = _sample_weeks_for_plan(db, plan_id, all_weeks)
        workouts_by_week = {}
        for week in sample_weeks:
            workouts = db.execute(
                "SELECT w.*, 0 AS done FROM workouts w WHERE w.week_id = ? ORDER BY w.day_of_week, w.sort_order",
                (week["id"],),
            ).fetchall()
            workouts_by_week[week["id"]] = workouts

        return render_template(
            "plans/detail.html",
            plan=plan,
            weeks=sample_weeks,
            is_sample=True,
            locked=True,
            workouts_by_week=workouts_by_week,
            session_notes_by_workout={},
            added=added,
            is_expired=is_expired,
            effort_guide=effort_guide,
            who_for_list=split_lines(plan["who_for"]),
            nutrition_tips_list=split_lines(plan["nutrition_tips"]),
            next_steps_list=split_lines(plan["next_steps_list"]),
            included_list=_plan_included_list(plan, len(all_weeks)),
        )

    workouts_by_week = {}
    for week in all_weeks:
        workouts = db.execute(
            """
            SELECT w.*,
                EXISTS(SELECT 1 FROM workout_logs wl WHERE wl.workout_id = w.id AND wl.user_id = ?) AS done
            FROM workouts w
            WHERE w.week_id = ?
            ORDER BY w.day_of_week, w.sort_order
            """,
            (g.user["id"], week["id"]),
        ).fetchall()
        workouts_by_week[week["id"]] = workouts

    session_notes_by_workout = {
        row["workout_id"]: row["note"]
        for row in db.execute(
            """SELECT sn.workout_id, sn.note FROM session_notes sn
               JOIN workouts w ON sn.workout_id = w.id
               JOIN plan_weeks pw ON w.week_id = pw.id
               WHERE sn.user_id = ? AND pw.plan_id = ?""",
            (g.user["id"], plan_id),
        ).fetchall()
    }

    return render_template(
        "plans/detail.html",
        plan=plan,
        weeks=all_weeks,
        is_sample=False,
        locked=False,
        workouts_by_week=workouts_by_week,
        session_notes_by_workout=session_notes_by_workout,
        added=added,
        is_expired=is_expired,
        effort_guide=effort_guide,
        who_for_list=split_lines(plan["who_for"]),
        nutrition_tips_list=split_lines(plan["nutrition_tips"]),
        next_steps_list=split_lines(plan["next_steps_list"]),
        included_list=_plan_included_list(plan, len(all_weeks)),
    )


@bp.route("/plans/<int:plan_id>/week/<int:week_number>/day/<int:day_of_week>")
@login_required
def day_detail(plan_id, week_number, day_of_week):
    """A single day's full workout detail — the drill-down from a day card on
    the week view (dashboard's Today card, or a plan's week-by-week list).
    Mirrors plan_detail's access/locking rules exactly: a non-member only
    ever sees sample weeks, so a day outside those weeks 404s for them the
    same way plan_detail would simply omit it from the page."""
    db = get_db()
    plan = db.execute("SELECT * FROM training_plans WHERE id = ?", (plan_id,)).fetchone()
    if plan is None:
        abort(404)

    added = db.execute(
        "SELECT * FROM user_plans WHERE user_id = ? AND plan_id = ?", (g.user["id"], plan_id)
    ).fetchone()
    has_access = bool(added) and added["status"] != "expired"

    week = db.execute(
        "SELECT * FROM plan_weeks WHERE plan_id = ? AND week_number = ?", (plan_id, week_number)
    ).fetchone()
    if week is None:
        abort(404)

    if not has_access:
        sample_weeks = _sample_weeks_for_plan(
            db, plan_id, db.execute(
                "SELECT * FROM plan_weeks WHERE plan_id = ? ORDER BY week_number", (plan_id,)
            ).fetchall(),
        )
        if week["id"] not in {w["id"] for w in sample_weeks}:
            # Outside the free sample — same boundary plan_detail enforces,
            # just applied to a single day instead of a whole week section.
            abort(404)

    workout = db.execute(
        """SELECT w.*,
               EXISTS(SELECT 1 FROM workout_logs wl WHERE wl.workout_id = w.id AND wl.user_id = ?) AS done
           FROM workouts w WHERE w.week_id = ? AND w.day_of_week = ? ORDER BY w.sort_order LIMIT 1""",
        (g.user["id"], week["id"], day_of_week),
    ).fetchone()
    if workout is None:
        abort(404)

    existing_note = None
    if has_access:
        note_row = db.execute(
            "SELECT note FROM session_notes WHERE user_id = ? AND workout_id = ?",
            (g.user["id"], workout["id"]),
        ).fetchone()
        existing_note = note_row["note"] if note_row else None

    days = {1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday", 5: "Friday", 6: "Saturday", 7: "Sunday"}

    return render_template(
        "plans/day_detail.html",
        plan=plan,
        week=week,
        workout=workout,
        day_name=days.get(day_of_week, ""),
        day_of_week=day_of_week,
        has_access=has_access,
        existing_note=existing_note,
    )


@bp.route("/plans/<int:plan_id>/add", methods=("POST",))
@login_required
def add_plan(plan_id):
    db = get_db()
    plan = db.execute("SELECT * FROM training_plans WHERE id = ?", (plan_id,)).fetchone()
    if plan is None:
        abort(404)

    existing = db.execute(
        "SELECT * FROM user_plans WHERE user_id = ? AND plan_id = ?", (g.user["id"], plan_id)
    ).fetchone()

    if plan["price_cents"] > 0 and not (existing and existing["status"] != "expired"):
        # Paid plan the member doesn't already own (or whose access has fully
        # expired, grace period included): send to Yoco checkout. A plan
        # that's merely paused is still owned and access hasn't lapsed, so
        # reactivating it below doesn't charge again.
        redirect_url = create_checkout(
            product_type="plan",
            amount_cents=plan["price_cents"],
            user=g.user,
            success_path="main.plan_detail",
            cancel_path="main.plan_detail",
            metadata={"product_ref_id": plan_id},
        )
        return redirect(redirect_url)

    if existing and existing["status"] != "expired":
        # Already owned and still in its access window (active or paused):
        # just reactivate it in place, keeping its original started_at so
        # "today's session" and the expiry countdown don't reset.
        db.execute(
            "UPDATE user_plans SET status = 'active' WHERE user_id = ? AND plan_id = ?",
            (g.user["id"], plan_id),
        )
        _pause_other_active_plans(db, g.user["id"], plan_id)
        db.commit()
        flash(f'"{plan["title"]}" is now your active plan.', "success")
        return redirect(url_for("main.plan_detail", plan_id=plan_id))

    expires_at = None  # free plans (the starter plan) never expire
    db.execute(
        """INSERT INTO user_plans (user_id, plan_id, started_at, expires_at)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(user_id, plan_id) DO UPDATE SET
               status = 'active', started_at = excluded.started_at, expires_at = excluded.expires_at""",
        (g.user["id"], plan_id, _now_iso(), expires_at),
    )
    # Only one plan should be active at a time — running two plans' sessions
    # in parallel is confusing for a beginner, so adding this one pauses any
    # other plan the member currently has active (their progress is kept).
    _pause_other_active_plans(db, g.user["id"], plan_id)
    db.commit()
    flash(f'"{plan["title"]}" is now your active plan.', "success")
    return redirect(url_for("main.plan_detail", plan_id=plan_id))


@bp.route("/workouts/<int:workout_id>/toggle", methods=("POST",))
@login_required
def toggle_workout(workout_id):
    db = get_db()
    workout = db.execute("SELECT * FROM workouts WHERE id = ?", (workout_id,)).fetchone()
    if workout is None:
        abort(404)

    existing = db.execute(
        "SELECT * FROM workout_logs WHERE user_id = ? AND workout_id = ?",
        (g.user["id"], workout_id),
    ).fetchone()

    if existing:
        db.execute(
            "DELETE FROM workout_logs WHERE user_id = ? AND workout_id = ?",
            (g.user["id"], workout_id),
        )
    else:
        db.execute(
            "INSERT INTO workout_logs (user_id, workout_id) VALUES (?, ?)",
            (g.user["id"], workout_id),
        )
    db.commit()

    week = db.execute("SELECT * FROM plan_weeks WHERE id = ?", (workout["week_id"],)).fetchone()
    # Forms that submit this (the plan's week view, the day-detail page, the
    # dashboard's Today card) each include a hidden "next" field so marking a
    # session complete returns the member to wherever they actually were,
    # instead of always bouncing them to the full plan page.
    next_url = _safe_next_url(request.form.get("next"))
    if next_url:
        return redirect(next_url)
    return redirect(url_for("main.plan_detail", plan_id=week["plan_id"]) + f"#week-{week['week_number']}")


@bp.route("/tips")
@login_required
def tips():
    db = get_db()
    category = request.args.get("category")
    if category:
        rows = db.execute(
            "SELECT * FROM tips WHERE category = ? ORDER BY created_at DESC", (category,)
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM tips ORDER BY created_at DESC").fetchall()
    categories = db.execute(
        "SELECT DISTINCT category FROM tips WHERE category IS NOT NULL ORDER BY category"
    ).fetchall()
    return render_template(
        "tips/list.html",
        tips=rows,
        categories=categories,
        active_category=category,
        youtube_embed_src=_youtube_channel_embed_src(),
    )


def _youtube_channel_embed_src(channel_id=None):
    """Builds the src URL for an embedded feed of the channel's uploads.
    YouTube doesn't offer a direct 'embed this channel's videos' iframe, so
    this embeds the channel's auto-generated 'Uploads' playlist instead —
    every channel has one, it updates itself with every new video, and
    nothing needs maintaining here once it's set up. Every channel's uploads
    playlist ID is simply its channel ID with the "UC" prefix swapped for
    "UU". Accepts a channel ID (starting "UC") or an uploads playlist ID
    (starting "UU") directly; returns None (and the template shows a
    'not connected yet' message) until YOUTUBE_CHANNEL_ID is set."""
    channel_id = (channel_id or YOUTUBE_CHANNEL_ID or "").strip()
    if not channel_id:
        return None
    if channel_id.upper().startswith("UC"):
        playlist_id = "UU" + channel_id[2:]
    elif channel_id.upper().startswith("UU"):
        playlist_id = channel_id
    else:
        # Not a recognised channel/playlist ID (e.g. someone set this to a
        # handle like "@IncendoTraining" by mistake) — rather than build a
        # broken embed URL, treat it as not configured.
        return None
    return f"https://www.youtube.com/embed/videoseries?list={playlist_id}"


def _youtube_embed_url(video_url):
    """Converts a youtube.com/watch?v=, youtu.be/ or already-embed URL into an
    /embed/ URL suitable for an <iframe>. Returns None if it doesn't recognise
    the format (so a bad/placeholder URL just quietly doesn't render a video)."""
    if not video_url:
        return None
    video_url = video_url.strip()
    video_id = None
    if "youtu.be/" in video_url:
        video_id = video_url.split("youtu.be/")[-1].split("?")[0].split("&")[0]
    elif "watch?v=" in video_url:
        video_id = video_url.split("watch?v=")[-1].split("&")[0]
    elif "/embed/" in video_url:
        return video_url
    if video_id:
        return f"https://www.youtube.com/embed/{video_id}"
    return None


_ICON_WRAP = (
    '<svg class="discipline-icon" viewBox="0 0 24 24" width="16" height="16" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true">{}</svg>'
)

DISCIPLINE_ICONS = {
    # Swim: water waves (Lucide "waves", MIT/ISC-licensed — matches our
    # stroke-based icon style so it was adopted as-is)
    "Swim": _ICON_WRAP.format(
        '<path d="M2 6c.6-.5 1.2-1 2.5-1 2.5 0 2.5 2 5 2 2.5 0 2.5-2 5-2 2.5 0 2.5 2 5 2 1.3 0 1.9-.5 2.5-1"/>'
        '<path d="M2 12c.6-.5 1.2-1 2.5-1 2.5 0 2.5 2 5 2 2.5 0 2.5-2 5-2 2.5 0 2.5 2 5 2 1.3 0 1.9-.5 2.5-1"/>'
        '<path d="M2 18c.6-.5 1.2-1 2.5-1 2.5 0 2.5 2 5 2 2.5 0 2.5-2 5-2 2.5 0 2.5 2 5 2 1.3 0 1.9-.5 2.5-1"/>'
    ),
    # Bike: wheels + frame
    "Bike": _ICON_WRAP.format(
        '<circle cx="5.5" cy="17.5" r="3.5"/>'
        '<circle cx="18.5" cy="17.5" r="3.5"/>'
        '<path d="M5.5 17.5L10 8h5l3.5 9.5"/>'
        '<path d="M10 8l3-4h3"/>'
        '<path d="M7 17.5h11"/>'
    ),
    # Run: running figure (redrawn — clearer stride and arm positions than
    # the original so it still reads at 16-20px)
    "Run": _ICON_WRAP.format(
        '<circle cx="14" cy="4" r="1.7" fill="currentColor" stroke="none"/>'
        '<path d="M9.5 20l2-5-1.3-4.3 3-2.2 1.3 3.3 4 1.4"/>'
        '<path d="M7.5 14l2.7 1 2-3.8"/>'
        '<path d="M6.5 20l3.5-4"/>'
    ),
    # Strength: dumbbell
    "Strength": _ICON_WRAP.format(
        '<path d="M6.5 9v6M17.5 9v6"/>'
        '<path d="M4 10.5v3M20 10.5v3"/>'
        '<path d="M6.5 12h11"/>'
    ),
    # Recover: leaf (Lucide "leaf", MIT/ISC-licensed — reads more clearly as
    # calm/recovery than the original thin generic curve)
    "Recover": _ICON_WRAP.format(
        '<path d="M5 21c0-9 5-15 14-15 0 9-5 15-14 15z"/>'
        '<path d="M5 21c2-5 5.5-9 10-11.5"/>'
    ),
    # Race: checkered flag
    "Race": _ICON_WRAP.format(
        '<path d="M5 3v18"/>'
        '<path d="M5 4h5l1.5 1.5H17l-1 2.5 1 2.5h-6l-1.5-1.5H5z"/>'
    ),
    # Rest: crescent moon (Lucide "moon", MIT/ISC-licensed — cleaner, more
    # legible crescent than the original at small sizes)
    "Rest": _ICON_WRAP.format(
        '<path d="M20.5 14.3A8.5 8.5 0 1 1 9.7 3.5a7 7 0 0 0 10.8 10.8z"/>'
    ),
    # Brick: wheel+frame with a motion arrow (bike-to-run transition) — a
    # literal two-figure scene collapsed into noise at 16-20px, so this
    # keeps one clear glyph (bike) plus a directional cue instead
    "Brick": _ICON_WRAP.format(
        '<circle cx="5.5" cy="17.5" r="3.3"/>'
        '<path d="M5.5 17.5L9 10h3"/>'
        '<path d="M9 10l1.6-2.2h2"/>'
        '<path d="M12.5 17.5h3"/>'
        '<path d="M16.5 13.5l3 4-3 4"/>'
    ),
    # None: blank calendar day
    "None": _ICON_WRAP.format(
        '<rect x="4" y="5.5" width="16" height="15" rx="2"/>'
        '<path d="M4 10h16M8 3v4M16 3v4"/>'
    ),
}

_FALLBACK_ICON = _ICON_WRAP.format('<circle cx="12" cy="12" r="8"/>')


def _discipline_icon(discipline):
    """Maps a session/plan discipline label to a small inline SVG icon marker
    for display. Falls back to a plain circle outline for anything
    unrecognised so a new or custom discipline string never breaks rendering.
    Returned HTML is trusted (built entirely from the fixed strings above,
    never from user input) and marked safe so Jinja renders the <svg> rather
    than escaping it."""
    key = discipline.strip() if discipline else "None"
    svg = DISCIPLINE_ICONS.get(key, _FALLBACK_ICON)
    return Markup(svg)


def _session_steps(description):
    """Splits a workout's one-paragraph description into its individual
    instructions (warm-up, main set, cool-down, notes, ...) for display as
    separate lines instead of one dense block of text. Session descriptions
    are written as plain sentences separated by ". " (see content/starter_plan.py),
    so splitting on that is enough — there are no decimals or abbreviations
    like "e.g."/"RPE 2-4" that would break on a period in today's content.
    Falls back to returning the whole description as a single "step" for any
    future text that doesn't follow that convention, so this never loses or
    garbles content it doesn't recognise."""
    if not description:
        return []
    text = description.strip()
    # Keep the terminal punctuation on each piece; split right after ". "
    # (or "! "/"? ") so partial sentences aren't produced by a bare split(".").
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]


@bp.route("/ask-henri", methods=("GET", "POST"))
@login_required
def ask_henri():
    db = get_db()
    credits = get_question_credits(db, g.user["id"])
    has_free_question = not credits["free_question_used"]
    can_ask = has_free_question or credits["credits_remaining"] > 0

    if request.method == "POST":
        topic = request.form.get("topic", "").strip()
        question_text = request.form.get("question_text", "").strip()

        if not can_ask:
            flash("You're out of question credits. Buy another question or a 10-pack below.", "error")
        elif topic not in QUESTION_TOPICS:
            flash("Please choose a topic for your question.", "error")
        elif not question_text:
            flash("Please enter a question before sending.", "error")
        elif len(question_text) > QUESTION_MAX_LENGTH:
            flash(f"Keep your question to {QUESTION_MAX_LENGTH} characters or fewer — one thing at a time.", "error")
        else:
            db.execute(
                "INSERT INTO questions (user_id, topic, question_text) VALUES (?, ?, ?)",
                (g.user["id"], topic, question_text),
            )
            notify_new_question(g.user["name"], topic, question_text)
            if has_free_question:
                db.execute(
                    "UPDATE question_credits SET free_question_used = 1 WHERE user_id = ?",
                    (g.user["id"],),
                )
            else:
                db.execute(
                    "UPDATE question_credits SET credits_remaining = credits_remaining - 1 WHERE user_id = ?",
                    (g.user["id"],),
                )
            db.commit()
            flash("Your question has been sent to Henri.", "success")
            return redirect(url_for("main.ask_henri"))

    # Note: this view no longer passes a user's question history to the
    # template — that list already lives on the profile page ("My questions
    # to Henri") and showing it in both places was redundant.
    credits = get_question_credits(db, g.user["id"])  # re-read in case it just changed
    return render_template(
        "ask_henri.html",
        topics=QUESTION_TOPICS,
        max_length=QUESTION_MAX_LENGTH,
        credits=credits,
        has_free_question=not credits["free_question_used"],
        can_ask=(not credits["free_question_used"]) or credits["credits_remaining"] > 0,
        products=PRODUCTS,
        video_price_cents=VIDEO_PRICE_CENTS,
        coach_email=COACH_EMAIL,
    )


@bp.route("/ask-henri/buy/<product_type>", methods=("POST",))
@login_required
def buy_questions(product_type):
    if product_type not in ("question_single", "question_bundle10"):
        abort(404)
    redirect_url = create_checkout(
        product_type=product_type,
        amount_cents=PRODUCTS[product_type]["price_cents"],
        user=g.user,
        success_path="main.ask_henri",
        cancel_path="main.ask_henri",
    )
    return redirect(redirect_url)


# ---------- Personal video messages ----------

@bp.route("/video-message", methods=("GET", "POST"))
@login_required
def video_message_request():
    if request.method == "POST":
        occasion = request.form.get("occasion", "").strip()
        recipient_name = request.form.get("recipient_name", "").strip()
        message_brief = request.form.get("message_brief", "").strip()

        is_gift = occasion == "Birthday gift for someone else"
        if occasion not in VIDEO_OCCASIONS:
            flash("Please choose what the video is for.", "error")
        elif is_gift and not recipient_name:
            flash("Please tell Henri who the video is for.", "error")
        elif not message_brief:
            flash("Please tell Henri what you'd like said in the video.", "error")
        elif len(message_brief) > VIDEO_MESSAGE_MAX_LENGTH:
            flash(f"Keep your brief to {VIDEO_MESSAGE_MAX_LENGTH} characters or fewer.", "error")
        else:
            db = get_db()
            cur = db.execute(
                """INSERT INTO video_orders (user_id, occasion, recipient_name, message_brief, price_cents)
                   VALUES (?, ?, ?, ?, ?)""",
                (g.user["id"], occasion, recipient_name if is_gift else None, message_brief, VIDEO_PRICE_CENTS),
            )
            db.commit()
            order_id = cur.lastrowid

            redirect_url = create_checkout(
                product_type="video_order",
                amount_cents=VIDEO_PRICE_CENTS,
                user=g.user,
                success_path="main.profile",
                cancel_path="main.profile",
                metadata={"product_ref_id": order_id},
            )
            return redirect(redirect_url)

    return render_template(
        "video_message.html",
        occasions=VIDEO_OCCASIONS,
        max_length=VIDEO_MESSAGE_MAX_LENGTH,
        price_cents=VIDEO_PRICE_CENTS,
    )


@bp.route("/profile/videos/<int:order_id>/download")
@login_required
def download_video(order_id):
    db = get_db()
    order = db.execute(
        "SELECT * FROM video_orders WHERE id = ? AND user_id = ?", (order_id, g.user["id"])
    ).fetchone()
    if order is None or not order["video_filename"]:
        abort(404)
    from flask import send_from_directory
    import os as _os
    return send_from_directory(
        _os.environ.get("VIDEO_UPLOAD_DIR", "instance/video_uploads"),
        order["video_filename"],
        as_attachment=True,
        download_name=f"incendo-video-message-{order_id}.mp4",
    )


# ---------- Profile ----------

QUESTION_VISIBILITY_DAYS = 7


@bp.route("/profile", methods=("GET", "POST"))
@login_required
def profile():
    db = get_db()
    _expire_stale_plans(db, g.user["id"])

    if request.method == "POST":
        form_action = request.form.get("form_action")

        if form_action == "update_name":
            name = request.form.get("name", "").strip()
            if not name:
                flash("Your name can't be empty.", "error")
            else:
                db.execute("UPDATE users SET name = ? WHERE id = ?", (name, g.user["id"]))
                db.commit()
                flash("Your name has been updated.", "success")

        elif form_action == "change_password":
            from werkzeug.security import check_password_hash, generate_password_hash

            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_new_password", "")

            if not check_password_hash(g.user["password_hash"], current_password):
                flash("Your current password is incorrect.", "error")
            elif len(new_password) < 8:
                flash("New password must be at least 8 characters.", "error")
            elif new_password != confirm_password:
                flash("New passwords do not match.", "error")
            else:
                db.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(new_password), g.user["id"]),
                )
                db.commit()
                flash("Your password has been changed.", "success")

        elif form_action == "upload_photo":
            import os as _os
            from werkzeug.utils import secure_filename

            file = request.files.get("profile_photo")
            if not file or not file.filename:
                flash("Please choose an image to upload.", "error")
            elif file.filename.rsplit(".", 1)[-1].lower() not in ("jpg", "jpeg", "png", "webp"):
                flash("Please upload a JPG, PNG or WEBP image.", "error")
            else:
                upload_dir = _os.environ.get("PROFILE_PHOTO_DIR", "instance/profile_photos")
                _os.makedirs(upload_dir, exist_ok=True)
                ext = file.filename.rsplit(".", 1)[-1].lower()
                filename = secure_filename(f"user-{g.user['id']}.{ext}")
                # Remove any previous photo with a different extension so stale
                # files don't pile up if the user switches formats (e.g. png -> jpg).
                if g.user["profile_photo_filename"] and g.user["profile_photo_filename"] != filename:
                    old_path = _os.path.join(upload_dir, g.user["profile_photo_filename"])
                    if _os.path.exists(old_path):
                        _os.remove(old_path)
                file.save(_os.path.join(upload_dir, filename))
                db.execute(
                    "UPDATE users SET profile_photo_filename = ? WHERE id = ?",
                    (filename, g.user["id"]),
                )
                db.commit()
                flash("Profile picture updated.", "success")

        return redirect(url_for("main.profile"))

    my_plans = db.execute(
        """
        SELECT tp.*, up.status, up.started_at, up.expires_at,
            (SELECT COUNT(*) FROM workouts w JOIN plan_weeks pw ON w.week_id = pw.id WHERE pw.plan_id = tp.id) AS total_workouts,
            (SELECT COUNT(*) FROM workout_logs wl
                JOIN workouts w ON wl.workout_id = w.id
                JOIN plan_weeks pw ON w.week_id = pw.id
                WHERE pw.plan_id = tp.id AND wl.user_id = ?) AS completed_workouts
        FROM user_plans up
        JOIN training_plans tp ON up.plan_id = tp.id
        WHERE up.user_id = ?
        ORDER BY up.started_at DESC
        """,
        (g.user["id"], g.user["id"]),
    ).fetchall()

    # Questions older than QUESTION_VISIBILITY_DAYS drop off the member's own
    # profile view but stay in Henri's coach inbox for record-keeping — this
    # query is profile-only, coach_inbox() is untouched.
    cutoff = (_now() - timedelta(days=QUESTION_VISIBILITY_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    my_questions = db.execute(
        """
        SELECT q.*, a.body AS answer_body, a.answered_at
        FROM questions q
        LEFT JOIN answers a ON a.question_id = q.id
        WHERE q.user_id = ? AND q.created_at >= ?
        ORDER BY q.created_at DESC
        """,
        (g.user["id"], cutoff),
    ).fetchall()

    video_orders_list = db.execute(
        "SELECT * FROM video_orders WHERE user_id = ? ORDER BY created_at DESC",
        (g.user["id"],),
    ).fetchall()

    session_notes = db.execute(
        """
        SELECT sn.*, w.title AS workout_title, w.discipline, pw.week_number, pw.plan_id, tp.title AS plan_title
        FROM session_notes sn
        JOIN workouts w ON sn.workout_id = w.id
        JOIN plan_weeks pw ON w.week_id = pw.id
        JOIN training_plans tp ON pw.plan_id = tp.id
        WHERE sn.user_id = ?
        ORDER BY sn.updated_at DESC
        """,
        (g.user["id"],),
    ).fetchall()

    return render_template(
        "profile.html",
        my_plans=my_plans,
        my_questions=my_questions,
        question_visibility_days=QUESTION_VISIBILITY_DAYS,
        video_orders=video_orders_list,
        session_notes=session_notes,
    )


@bp.route("/workouts/<int:workout_id>/note", methods=("POST",))
@login_required
def save_session_note(workout_id):
    db = get_db()
    workout = db.execute("SELECT * FROM workouts WHERE id = ?", (workout_id,)).fetchone()
    if workout is None:
        abort(404)

    note = request.form.get("note", "").strip()
    if note:
        db.execute(
            """INSERT INTO session_notes (user_id, workout_id, note, updated_at) VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id, workout_id) DO UPDATE SET note = excluded.note, updated_at = excluded.updated_at""",
            (g.user["id"], workout_id, note, _now_iso()),
        )
    else:
        # Empty submission clears any existing note for this session.
        db.execute(
            "DELETE FROM session_notes WHERE user_id = ? AND workout_id = ?",
            (g.user["id"], workout_id),
        )
    db.commit()

    week = db.execute("SELECT * FROM plan_weeks WHERE id = ?", (workout["week_id"],)).fetchone()
    next_url = _safe_next_url(request.form.get("next"))
    if next_url:
        return redirect(next_url)
    return redirect(url_for("main.plan_detail", plan_id=week["plan_id"]) + f"#week-{week['week_number']}")


@bp.route("/profile/photo/<int:user_id>")
def profile_photo(user_id):
    """Serves a member's profile picture. Publicly reachable by filename-guess
    isn't a meaningful risk here (it's a photo, not sensitive data), but we
    still look it up by user id rather than trusting an arbitrary filename."""
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None or not user["profile_photo_filename"]:
        abort(404)
    from flask import send_from_directory
    import os as _os
    return send_from_directory(
        _os.environ.get("PROFILE_PHOTO_DIR", "instance/profile_photos"),
        user["profile_photo_filename"],
    )


# ---------- Coach (Henri) admin views ----------

@bp.route("/coach/inbox")
@coach_required
def coach_inbox():
    db = get_db()
    status_filter = request.args.get("status", "pending")
    if status_filter == "all":
        rows = db.execute(
            """
            SELECT q.*, u.name AS user_name, u.email AS user_email, a.body AS answer_body
            FROM questions q
            JOIN users u ON q.user_id = u.id
            LEFT JOIN answers a ON a.question_id = q.id
            ORDER BY q.created_at DESC
            """
        ).fetchall()
    else:
        rows = db.execute(
            """
            SELECT q.*, u.name AS user_name, u.email AS user_email, a.body AS answer_body
            FROM questions q
            JOIN users u ON q.user_id = u.id
            LEFT JOIN answers a ON a.question_id = q.id
            WHERE q.status = ?
            ORDER BY q.created_at DESC
            """,
            (status_filter,),
        ).fetchall()
    return render_template("coach/inbox.html", questions=rows, status_filter=status_filter)


@bp.route("/coach/inbox/<int:question_id>/reply", methods=("POST",))
@coach_required
def coach_reply(question_id):
    db = get_db()
    question = db.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
    if question is None:
        abort(404)
    body = request.form.get("body", "").strip()
    if not body:
        flash("Reply cannot be empty.", "error")
        return redirect(url_for("main.coach_inbox"))

    db.execute("INSERT INTO answers (question_id, body) VALUES (?, ?)", (question_id, body))
    db.execute("UPDATE questions SET status = 'answered' WHERE id = ?", (question_id,))
    db.commit()
    flash("Reply sent.", "success")
    return redirect(url_for("main.coach_inbox"))


@bp.route("/coach/video-orders")
@coach_required
def coach_video_orders():
    db = get_db()
    status_filter = request.args.get("status", "paid")
    query = """
        SELECT vo.*, u.name AS user_name, u.email AS user_email
        FROM video_orders vo
        JOIN users u ON vo.user_id = u.id
    """
    if status_filter == "all":
        rows = db.execute(query + " ORDER BY vo.created_at DESC").fetchall()
    else:
        rows = db.execute(
            query + " WHERE vo.status = ? ORDER BY vo.created_at DESC", (status_filter,)
        ).fetchall()
    return render_template("coach/video_orders.html", orders=rows, status_filter=status_filter)


@bp.route("/coach/video-orders/<int:order_id>/upload", methods=("POST",))
@coach_required
def coach_upload_video(order_id):
    import os as _os
    from werkzeug.utils import secure_filename

    db = get_db()
    order = db.execute("SELECT * FROM video_orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        abort(404)

    file = request.files.get("video_file")
    if not file or not file.filename:
        flash("Please choose a video file to upload.", "error")
        return redirect(url_for("main.coach_video_orders"))

    upload_dir = _os.environ.get("VIDEO_UPLOAD_DIR", "instance/video_uploads")
    _os.makedirs(upload_dir, exist_ok=True)
    filename = secure_filename(f"order-{order_id}-{file.filename}")
    file.save(_os.path.join(upload_dir, filename))

    db.execute(
        "UPDATE video_orders SET video_filename = ?, status = 'delivered', delivered_at = ? WHERE id = ?",
        (filename, _now_iso(), order_id),
    )
    db.commit()
    flash("Video uploaded and delivered to the member's profile.", "success")
    return redirect(url_for("main.coach_video_orders"))
