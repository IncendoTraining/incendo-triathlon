"""Seed script: creates Henri's coach account, loads the real free 4-week starter
plan content, and adds a placeholder longer plan + sample tips.

Run after `flask --app app init-db`. Safe to re-run: the starter plan is fully
rebuilt from content/starter_plan.py each time (so editing that file and
re-running this script updates the live content), everything else is
idempotent-ish.
"""
import json
import os
import sqlite3
import sys
from pathlib import Path

from werkzeug.security import generate_password_hash

sys.path.insert(0, str(Path(__file__).parent / "content"))
import starter_plan  # noqa: E402

DB_PATH = Path(os.environ.get("DATABASE_PATH", Path(__file__).parent / "instance" / "incendo.db"))


def run():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    _seed_coach(cur)
    _seed_starter_plan(cur)
    _seed_placeholder_full_plan(cur)
    _seed_tips(cur)

    conn.commit()
    conn.close()


def _seed_coach(cur):
    cur.execute("SELECT id FROM users WHERE email = ?", ("henri@incendotraining.com",))
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO users (email, password_hash, name, is_coach) VALUES (?, ?, ?, 1)",
            ("henri@incendotraining.com", generate_password_hash("changeme123"), "Henri"),
        )
        print("Created coach account: henri@incendotraining.com / changeme123 (CHANGE THIS PASSWORD)")


def _seed_starter_plan(cur):
    """(Re)builds the free 4-week starter plan from content/starter_plan.py."""
    p = starter_plan.PLAN

    cur.execute("SELECT id FROM training_plans WHERE is_starter_plan = 1")
    existing = cur.fetchone()
    if existing:
        plan_id = existing[0]
        # Rebuild weeks/workouts from scratch so edits to starter_plan.py take effect.
        # user_plans / workout_logs reference workouts via FK cascade, so logs for the
        # old workout rows are cleared too (acceptable for a content refresh of free content).
        cur.execute("DELETE FROM plan_weeks WHERE plan_id = ?", (plan_id,))
        cur.execute(
            """UPDATE training_plans SET
                title=?, description=?, discipline=?, duration_weeks=?, level=?,
                tagline=?, welcome_heading=?, welcome_body=?, who_for=?, who_not_for=?,
                effort_guide=?, nutrition_tips=?, after_plan_heading=?, after_plan_body=?,
                next_steps_body=?, next_steps_list=?, disclaimer=?
               WHERE id=?""",
            (
                p["title"], p["description"], p["discipline"], p["duration_weeks"], p["level"],
                p["tagline"], p["welcome_heading"], p["welcome_body"], p["who_for"], p["who_not_for"],
                json.dumps(p["effort_guide"]), p["nutrition_tips"], p["after_plan_heading"],
                p["after_plan_body"], p["next_steps_body"], p["next_steps_list"], p["disclaimer"],
                plan_id,
            ),
        )
        print("Updated existing free starter plan with latest content.")
    else:
        cur.execute(
            """INSERT INTO training_plans
               (title, description, discipline, duration_weeks, level, is_starter_plan, is_free,
                tagline, welcome_heading, welcome_body, who_for, who_not_for, effort_guide,
                nutrition_tips, after_plan_heading, after_plan_body, next_steps_body,
                next_steps_list, disclaimer)
               VALUES (?, ?, ?, ?, ?, 1, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                p["title"], p["description"], p["discipline"], p["duration_weeks"], p["level"],
                p["tagline"], p["welcome_heading"], p["welcome_body"], p["who_for"], p["who_not_for"],
                json.dumps(p["effort_guide"]), p["nutrition_tips"], p["after_plan_heading"],
                p["after_plan_body"], p["next_steps_body"], p["next_steps_list"], p["disclaimer"],
            ),
        )
        plan_id = cur.lastrowid
        print("Created free 4-week starter plan with real content.")

    for week in starter_plan.WEEKS:
        cur.execute(
            """INSERT INTO plan_weeks
               (plan_id, week_number, focus, intro_body, nutrition_note, recovery_note, coaching_lesson)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                plan_id, week["week_number"], week["focus"], week["intro_body"],
                week["nutrition_note"], week["recovery_note"], week["coaching_lesson"],
            ),
        )
        week_id = cur.lastrowid
        for d in week["days"]:
            cur.execute(
                """INSERT INTO workouts
                   (week_id, day_of_week, discipline, title, description, coach_cue,
                    duration_minutes, sort_order)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 0)""",
                (
                    week_id, d["day"], d["discipline"], d["title"], d.get("description"),
                    d.get("coach_cue"), d.get("duration_minutes"),
                ),
            )


def _seed_placeholder_full_plan(cur):
    """A longer sample plan for the library — still placeholder, clearly labeled.
    Replace with real content from Henri the same way starter_plan.py was used."""
    cur.execute("SELECT id FROM training_plans WHERE title = ?", ("Ironman Full Build — 16 Week (sample)",))
    if cur.fetchone():
        return

    cur.execute(
        """INSERT INTO training_plans
           (title, description, discipline, duration_weeks, level, is_starter_plan, is_free, price_cents)
           VALUES (?, ?, ?, ?, ?, 0, 0, ?)""",
        (
            "Ironman Full Build — 16 Week (sample)",
            "Placeholder structure for a full Ironman build, progressing from base to peak to "
            "taper. Session details here are generic placeholders — replace with Henri's real "
            "programming the same way the free starter plan content was loaded.",
            "Ironman Triathlon",
            16,
            "Intermediate",
            90000,  # R900.00
        ),
    )
    plan_id = cur.lastrowid

    disciplines_cycle = ["Swim", "Bike", "Run", "Rest", "Bike", "Run", "Swim"]
    for week_num in range(1, 17):
        focus = "Base building" if week_num <= 8 else ("Peak volume" if week_num <= 14 else "Taper")
        cur.execute(
            "INSERT INTO plan_weeks (plan_id, week_number, focus) VALUES (?, ?, ?)",
            (plan_id, week_num, focus),
        )
        week_id = cur.lastrowid
        for day in range(1, 8):
            discipline = disciplines_cycle[day - 1]
            if discipline == "Rest":
                cur.execute(
                    """INSERT INTO workouts (week_id, day_of_week, discipline, title, description, sort_order)
                       VALUES (?, ?, 'Rest', 'Rest day', 'Full recovery — light stretching or mobility only.', 0)""",
                    (week_id, day),
                )
            else:
                cur.execute(
                    """INSERT INTO workouts
                       (week_id, day_of_week, discipline, title, description, duration_minutes, sort_order)
                       VALUES (?, ?, ?, ?, ?, ?, 0)""",
                    (
                        week_id, day, discipline, f"{discipline} session — placeholder",
                        "Replace with real workout detail from Henri's programming.", 45,
                    ),
                )
    print("Created placeholder 16-week Ironman Full Build (sample) plan.")


def _seed_tips(cur):
    cur.execute("SELECT COUNT(*) FROM tips")
    if cur.fetchone()[0] > 0:
        return
    # video_url is optional — leave as None until Henri supplies real links from the
    # INCENDO Training YouTube channel; the tip card embeds it automatically when present.
    tips = [
        ("Nutrition", "Fuel before you're hungry", "On the bike, start eating within the first 20 minutes. Waiting until you feel hunger or fatigue means you're already behind.", None),
        ("Swim", "Relax your hands", "A tense, clawed hand creates drag. Keep your fingers loose with a slight gap — your forearm does the catching, not your fingers.", None),
        ("Run", "Practice your race-day nutrition on long runs", "Never try anything new on race day. Use your long runs to rehearse exactly what you'll eat and drink during the marathon leg.", None),
        ("Mindset", "Break the race into segments", "An Ironman is less overwhelming in pieces. Focus on finishing the swim, then the next aid station, then the next lap — not the full distance at once.", None),
        ("Recovery", "Sleep is your biggest recovery tool", "No supplement or recovery boot replaces consistent sleep. Prioritize 7-9 hours, especially after key sessions.", None),
        ("Swim", "Bilateral breathing builds balance", "Practising breathing on both sides — even if race day you'll breathe to your stronger side — keeps your stroke symmetrical and stops you drifting off course in open water.", None),
        ("Swim", "Sight every 6-8 strokes in open water", "Lift your eyes just above the waterline for a quick look, then drop back into your stroke. Sighting too often wastes energy; too rarely and you swim off line.", None),
        ("Bike", "Pedal in circles, not just down", "Focus on pulling up and through the back of the stroke, not just mashing down. A smoother, rounder pedal stroke saves your legs for the run.", None),
        ("Bike", "Keep your long rides mostly easy", "Long rides build your aerobic engine, not your top speed. If you can't hold a conversation, you're going too hard for the gains you're actually after.", None),
        ("Bike", "Practice drinking without slowing down", "Reaching for your bottle shouldn't break your rhythm. Rehearse it on easy rides until you can drink, look up and stay steady without wobbling.", None),
        ("Run", "Run off the bike regularly", "Brick runs teach your legs what race day actually feels like. Even a short 10-15 minute jog straight after a ride is worth more than an isolated run session.", None),
        ("Run", "Cadence over stride length", "Aim for quick, light steps rather than long, reaching strides. A higher cadence usually means less impact and less risk of injury over a long race.", None),
        ("Nutrition", "Practice your gut, not just your legs", "Your stomach needs training too. Test every gel, drink and bar you plan to use on race day during long sessions — never for the first time on race morning.", None),
        ("Nutrition", "Hydrate before you're thirsty", "Thirst is a lagging indicator. In hot conditions, sip consistently from the start of a session rather than waiting until your mouth feels dry.", None),
        ("Recovery", "An easy day should actually feel easy", "If every session feels hard, nothing gets the chance to adapt. Protect your easy days as fiercely as your hard ones — that contrast is what makes you faster.", None),
        ("Recovery", "Watch your resting heart rate", "A resting heart rate that's noticeably higher than normal for a few mornings in a row is often the first sign you need an easier week, not a harder one.", None),
        ("Mindset", "Control the controllables", "You can't control the weather, the field or a flat tyre. Focus your energy on pacing, fuelling and attitude — the things that are actually in your hands.", None),
        ("Mindset", "Write down your 'why'", "On the days when motivation is low, a clear reason for why you signed up in the first place is often what gets you out the door.", None),
        ("Mindset", "Rehearse your race morning", "Know exactly what you'll eat, wear and do in the hours before the gun goes. A familiar routine quiets race-day nerves better than anything else.", None),
    ]
    cur.executemany("INSERT INTO tips (category, title, body, video_url) VALUES (?, ?, ?, ?)", tips)
    print(f"Seeded {len(tips)} training tips.")


if __name__ == "__main__":
    run()
