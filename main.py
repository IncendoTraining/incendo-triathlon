import json

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from auth import coach_required, login_required
from db import get_db

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    if g.user:
        return redirect(url_for("main.dashboard"))
    return render_template("index.html")


@bp.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    my_plans = db.execute(
        """
        SELECT tp.*, up.status, up.started_at,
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

    recent_tips = db.execute(
        "SELECT * FROM tips ORDER BY created_at DESC LIMIT 3"
    ).fetchall()

    my_questions = db.execute(
        """
        SELECT q.*, a.body AS answer_body, a.answered_at
        FROM questions q
        LEFT JOIN answers a ON a.question_id = q.id
        WHERE q.user_id = ?
        ORDER BY q.created_at DESC
        LIMIT 3
        """,
        (g.user["id"],),
    ).fetchall()

    return render_template(
        "dashboard.html", my_plans=my_plans, recent_tips=recent_tips, my_questions=my_questions
    )


@bp.route("/plans")
@login_required
def plan_library():
    db = get_db()
    plans = db.execute(
        """
        SELECT tp.*,
            EXISTS(SELECT 1 FROM user_plans up WHERE up.plan_id = tp.id AND up.user_id = ?) AS added
        FROM training_plans tp
        ORDER BY tp.is_starter_plan DESC, tp.created_at DESC
        """,
        (g.user["id"],),
    ).fetchall()
    return render_template("plans/library.html", plans=plans)


@bp.route("/plans/<int:plan_id>")
@login_required
def plan_detail(plan_id):
    db = get_db()
    plan = db.execute("SELECT * FROM training_plans WHERE id = ?", (plan_id,)).fetchone()
    if plan is None:
        abort(404)

    weeks = db.execute(
        "SELECT * FROM plan_weeks WHERE plan_id = ? ORDER BY week_number", (plan_id,)
    ).fetchall()

    workouts_by_week = {}
    for week in weeks:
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

    added = db.execute(
        "SELECT * FROM user_plans WHERE user_id = ? AND plan_id = ?", (g.user["id"], plan_id)
    ).fetchone()

    effort_guide = json.loads(plan["effort_guide"]) if plan["effort_guide"] else None

    def split_lines(text):
        return [line.strip() for line in text.split("\n") if line.strip()] if text else []

    return render_template(
        "plans/detail.html",
        plan=plan,
        weeks=weeks,
        workouts_by_week=workouts_by_week,
        added=added,
        effort_guide=effort_guide,
        who_for_list=split_lines(plan["who_for"]),
        nutrition_tips_list=split_lines(plan["nutrition_tips"]),
        next_steps_list=split_lines(plan["next_steps_list"]),
    )


@bp.route("/plans/<int:plan_id>/add", methods=("POST",))
@login_required
def add_plan(plan_id):
    db = get_db()
    plan = db.execute("SELECT * FROM training_plans WHERE id = ?", (plan_id,)).fetchone()
    if plan is None:
        abort(404)
    db.execute(
        "INSERT OR IGNORE INTO user_plans (user_id, plan_id) VALUES (?, ?)",
        (g.user["id"], plan_id),
    )
    db.commit()
    flash(f'"{plan["title"]}" added to your profile.', "success")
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
    return render_template("tips/list.html", tips=rows, categories=categories, active_category=category)


@bp.route("/ask-henri", methods=("GET", "POST"))
@login_required
def ask_henri():
    db = get_db()
    if request.method == "POST":
        question_text = request.form.get("question_text", "").strip()
        if not question_text:
            flash("Please enter a question before sending.", "error")
        else:
            db.execute(
                "INSERT INTO questions (user_id, question_text) VALUES (?, ?)",
                (g.user["id"], question_text),
            )
            db.commit()
            flash("Your question has been sent to Henri.", "success")
            return redirect(url_for("main.ask_henri"))

    my_questions = db.execute(
        """
        SELECT q.*, a.body AS answer_body, a.answered_at
        FROM questions q
        LEFT JOIN answers a ON a.question_id = q.id
        WHERE q.user_id = ?
        ORDER BY q.created_at DESC
        """,
        (g.user["id"],),
    ).fetchall()
    return render_template("ask_henri.html", my_questions=my_questions)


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
