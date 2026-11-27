-- INCENDO Training database schema

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL,
    is_coach INTEGER NOT NULL DEFAULT 0,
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
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    status TEXT NOT NULL DEFAULT 'active', -- active, completed, paused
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

CREATE TABLE IF NOT EXISTS tips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    category TEXT, -- e.g. Nutrition, Swim, Bike, Run, Mindset, Recovery
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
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
