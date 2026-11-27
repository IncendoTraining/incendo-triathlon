# INCENDO Triathlon

A web app for triathlon coaching: free accounts, a free 4-week starter plan (real
content, loaded from your source document), a training plan library with progress
tracking, training tips, and direct Ask Henri Q&A. Styled to match the real INCENDO
brand (logo, flame mark, dark/coral palette).

## Stack

- **Backend:** Python 3 + Flask (server-rendered, no JS framework needed)
- **Database:** SQLite (file-based, zero setup — easy to swap for Postgres later)
- **Auth:** Email/password with Werkzeug's secure password hashing + Flask sessions
- **Frontend:** Server-rendered Jinja templates + plain CSS, styled from your real brand assets

## Running it locally

```bash
cd incendo-training
export FLASK_APP=app.py

# First time only: create the database tables
python3 -m flask init-db

# First time only (and any time you edit content/starter_plan.py):
# loads/refreshes Henri's account + the real starter plan content + sample data
python3 seed.py

# Run the dev server
python3 -m flask run --host=0.0.0.0 --port=5000
```

Visit `http://localhost:5000`.

## Important: change Henri's password

The seed script creates a coach login:

- **Email:** henri@incendotraining.com
- **Password:** changeme123

**Change this password before going live.** Easiest way right now: log in as Henri,
then update the password directly in the database, or ask me to add a
"change password" settings page (not built yet — flagged below).

## What's built

- Free account signup/login, auto-enrollment in the free 4-week starter plan
- The free 4-week starter plan with your real content: welcome/who-this-is-for,
  effort guide, nutrition tips, all 4 weeks of daily sessions with coach's cues,
  weekly nutrition/recovery/coaching-lesson footers, and the closing "after the four
  weeks" section — all editable from one file (see below)
- Training plan library — browse, add plans to your profile, view week-by-week workouts
- Progress tracking — check off individual workouts, see completion % on the dashboard
- Training tips section with category filtering
- Ask Henri — members submit questions; Henri has a coach-only inbox to reply;
  replies show up on the member's dashboard and Ask Henri page
- Real INCENDO branding — logo, flame mark, favicon, and a dark/white/coral palette
  sampled directly from your brand assets

## Editing the starter plan content

The real plan content lives in `content/starter_plan.py` as plain Python data (not
buried in the database), so it's easy to review and change. Edit that file, then
re-run `python3 seed.py` — it rebuilds the starter plan's weeks/workouts from the
file every time, so your edits take effect immediately.

## What's still placeholder / needs your input

1. **The "Ironman Full Build — 16 Week" library plan** is still a structural
   placeholder (generic session text). Send its real week-by-week content the same
   way you sent the starter plan and I'll load it in as a second file, the same way.
2. **Password reset / change password flow** — not built yet, worth adding before launch.
3. **Deployment** — this runs locally right now. When you're ready to make it public,
   I can help deploy it (e.g. to Render, Railway, Fly.io, or similar) with a proper
   production server and a persistent database.
4. **Email notifications** — e.g. notifying a member by email when Henri replies.
   Not built yet; can add if wanted.

## Project structure

```
incendo-training/
├── app.py                      # Flask app factory, CLI command for init-db
├── auth.py                     # signup/login/logout, login_required & coach_required decorators
├── main.py                     # dashboard, plan library, workouts, tips, ask-henri, coach inbox
├── db.py                       # SQLite connection helpers
├── schema.sql                  # database schema
├── seed.py                     # creates Henri's account, loads real + placeholder plan content
├── content/
│   └── starter_plan.py         # the real free 4-week plan content — edit this to update it
├── static/
│   ├── css/style.css           # brand styling
│   └── img/                    # logo, flame mark, favicon (from your uploaded assets)
└── templates/                  # Jinja templates (base layout + all pages)
```
