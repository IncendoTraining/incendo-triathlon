-- INCENDO Training database schema

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL,
    is_coach INTEGER NOT NULL DEFAULT 0,
    profile_photo_filename TEXT, -- set when the user uploads a profile picture; served from a private path, not static/
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS training_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    discipline TEXT NOT NULL DEFAULT 'Ironman Triathlon',
    duration_weeks INTEGER NOT NULL,
    level TEXT, -- e.g. Beginner, Intermediate, Advanced
    is_starter_plan INTEGER NOT NULL DEFAULT 0,
    is_free INTEGER NOT NULL DEFAULT 0,
    price_cents INTEGER NOT NULL DEFAULT 0, -- 0 = free; otherwise ZAR cents (e.g. 35000 = R350.00)
    -- Rich intro content (from source plan documents), all optional
    tagline TEXT,              -- e.g. "SWIM | BIKE | RUN | STRENGTH | RECOVER"
    welcome_heading TEXT,      -- e.g. "WELCOME - START WHERE YOU ARE"
    welcome_body TEXT,
    who_for TEXT,              -- newline-separated bullet list
    who_not_for TEXT,
    effort_guide TEXT,         -- JSON array of {rpe, feel, talk_test}
    nutrition_tips TEXT,       -- newline-separated bullet list
    after_plan_heading TEXT,
    after_plan_body TEXT,
    next_steps_body TEXT,
    next_steps_list TEXT,      -- newline-separated bullet list
    disclaimer TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS plan_weeks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id INTEGER NOT NULL REFERENCES training_plans(id) ON DELETE CASCADE,
    week_number INTEGER NOT NULL,
    focus TEXT, -- e.g. "START SIMPLE", "GENTLE ENDURANCE"
    intro_body TEXT, -- short paragraph under the week focus heading
    nutrition_note TEXT,
    recovery_note TEXT,
    coaching_lesson TEXT,
    UNIQUE(plan_id, week_number)
);

CREATE TABLE IF NOT EXISTS workouts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_id INTEGER NOT NULL REFERENCES plan_weeks(id) ON DELETE CASCADE,
    day_of_week INTEGER NOT NULL, -- 1=Mon ... 7=Sun
    discipline TEXT NOT NULL, -- Swim, Bike, Run, Strength, Rest, Brick, None
    title TEXT NOT NULL,
    description TEXT,
    coach_cue TEXT,
    duration_minutes INTEGER,
    distance TEXT, -- free text e.g. "3.8km" or "42km"
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS user_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_id INTEGER NOT NULL REFERENCES training_plans(id) ON DELETE CASCADE,
    started_at TEXT NOT NULL DEFAULT (datetime('now')), -- activation date; "today's session" and expiry are both measured from here
    status TEXT NOT NULL DEFAULT 'active', -- active, completed, paused, expired
    expires_at TEXT, -- NULL = never expires (free starter plan); otherwise started_at + duration_weeks + 2 week grace period
    UNIQUE(user_id, plan_id)
);

CREATE TABLE IF NOT EXISTS workout_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    workout_id INTEGER NOT NULL REFERENCES workouts(id) ON DELETE CASCADE,
    completed_at TEXT NOT NULL DEFAULT (datetime('now')),
    notes TEXT,
    UNIQUE(user_id, workout_id)
);

-- Personal notes a member adds to a session. Kept separate from workout_logs
-- (which only exists while a workout is marked complete and is deleted when
-- un-toggled) so a note survives checking/unchecking a session, and shows up
-- on the member's profile regardless of completion status.
CREATE TABLE IF NOT EXISTS session_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    workout_id INTEGER NOT NULL REFERENCES workouts(id) ON DELETE CASCADE,
    note TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, workout_id)
);

CREATE TABLE IF NOT EXISTS tips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    category TEXT, -- e.g. Nutrition, Swim, Bike, Run, Mindset, Recovery
    video_url TEXT, -- optional YouTube URL (watch or youtu.be link) embedded on the tip card
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    topic TEXT, -- e.g. Training sessions, Race prep, Nutrition, Recovery, Mindset, Equipment
    question_text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- pending, answered
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    answered_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Each user gets 1 free question for life, then spends credits (1 credit = 1 question).
-- Credits are topped up via paid orders (single question R15, or a 10-pack bundle).
CREATE TABLE IF NOT EXISTS question_credits (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    free_question_used INTEGER NOT NULL DEFAULT 0,
    credits_remaining INTEGER NOT NULL DEFAULT 0
);

-- Personal video message orders (birthday wish/gift, motivational, fan message, advice) at R1500
CREATE TABLE IF NOT EXISTS video_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    occasion TEXT NOT NULL, -- Birthday wish, Birthday gift, Motivational message, Fan message, Advice/tips
    recipient_name TEXT, -- who it's for, when it's a gift
    message_brief TEXT NOT NULL, -- what they want Henri to say
    status TEXT NOT NULL DEFAULT 'awaiting_payment', -- awaiting_payment, paid, in_progress, delivered
    price_cents INTEGER NOT NULL DEFAULT 150000, -- R1500.00
    video_filename TEXT, -- set by Henri once uploaded (served from a private, non-public path)
    due_at TEXT, -- paid_at + 7 days
    paid_at TEXT,
    delivered_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Generic payment record for every paid product (questions, video orders, paid plans), reconciled against Yoco
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_type TEXT NOT NULL, -- question_single, question_bundle10, video_order, plan
    product_ref_id INTEGER, -- video_orders.id or training_plans.id, when applicable
    amount_cents INTEGER NOT NULL,
    currency TEXT NOT NULL DEFAULT 'ZAR',
    yoco_checkout_id TEXT, -- Yoco Checkout API id, used to verify/reconcile via webhook
    status TEXT NOT NULL DEFAULT 'pending', -- pending, successful, failed
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT
);
