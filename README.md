# INCENDO Triathlon

A web app for triathlon coaching: free accounts, a free 4-week starter plan (real
content, loaded from your source document), a training plan library with paid plans
and progress tracking, training tips with video embeds, direct Ask Henri Q&A (free
question + paid credits), personal video messages from Henri, and dashboard promos
for Ask Henri / personal video / 1:1 coaching. Styled to match the real INCENDO
brand (logo, flame mark, dark/coral palette). Payments run through Yoco.

## Stack

- **Backend:** Python 3 + Flask (server-rendered, no JS framework needed)
- **Database:** SQLite (file-based, zero setup — easy to swap for Postgres later)
- **Auth:** Email/password with Werkzeug's secure password hashing + Flask sessions
- **Payments:** Yoco Checkout (hosted payment page + webhook)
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

## Setting up Yoco payments

The app uses [Yoco](https://www.yoco.com)'s hosted Checkout to charge for: Ask Henri
question credits (R15 single / R100 for 10), the personal video message (R1500), and
paid training plans (e.g. the 16-week plan, R900).

**Until you add your real Yoco key, the app runs in test mode**: anywhere a user
would be sent to Yoco's payment page, they instead see a plain "Test checkout" page
with a "Simulate successful payment" button. This lets the whole purchase → fulfil
flow (credits granted, video order marked paid, plan unlocked) be tested end-to-end
without real money or real Yoco keys. Nothing else needs to change when you go live —
the app detects the key and switches over automatically.

**To go live:**

1. Create a Yoco merchant account at [yoco.com](https://www.yoco.com) if you haven't already.
2. In the Yoco portal, find your **secret key** (Online payments → API keys).
3. On Render: go to your service → **Environment** tab → add `YOCO_SECRET_KEY` with
   that value, then save (Render will redeploy automatically).
4. In the Yoco portal, register a webhook pointing at:
   `https://<your-domain>/payments/webhook` — this is how Yoco confirms a payment
   succeeded even if the user closes their browser before being redirected back.
5. (Optional, recommended) Once Yoco gives you a webhook signing secret, add it as
   `YOCO_WEBHOOK_SECRET` too, and ask me to wire up signature verification in
   `payments.py` (`verify_webhook_signature`) — right now it accepts all webhooks
   when no secret is set, which is fine for getting started but should be tightened
   before relying on it for real money.

## What's built

**Core**
- Free account signup/login, auto-enrollment in the free 4-week starter plan
- Signup page shows the free-account benefits (starter plan, tips, Ask Henri, progress tracking)
- Real INCENDO branding — logo, flame mark, favicon, and a dark/white/coral palette
  sampled directly from your brand assets

**Training plans**
- The free 4-week starter plan with your real content: welcome/who-this-is-for,
  effort guide, nutrition tips, all 4 weeks of daily sessions with coach's cues,
  weekly nutrition/recovery/coaching-lesson footers, and the closing "after the four
  weeks" section — all editable from one file (see below)
- Training plan library — browse, buy paid plans or add free ones, view week-by-week workouts
- **Paid plans**: priced in the library/detail page; buying sends the user to Yoco
  checkout; once paid, access runs for the plan's duration **plus a 2-week grace
  period**, then automatically flips to "expired" and the week-by-week content
  re-locks (the plan's intro content stays visible so they can renew)
- Plan pages are hardened against casual copying (text selection, right-click and
  printing are disabled) — not real DRM, just a reasonable deterrent; see note below
- Progress tracking — check off individual workouts, see completion % on the dashboard
- **Dashboard "today's session"** — shows the workout for "today" counted from the day
  the member activated their plan (day 1 = activation date), not the literal calendar weekday

**Ask Henri**
- Each member gets **1 free question for life**; after that, R15 for a single
  question or R100 for a 10-question bundle (credits never expire)
- Questions use a pre-loaded topic picker (Training sessions, Race prep, Nutrition,
  Recovery, Mindset, Equipment) and a 280-character limit to keep each question focused
  on one thing
- Coach-only inbox to reply; replies show up on the member's dashboard and Ask Henri page

**Personal video messages**
- Members can request a personal video from Henri (R1500): birthday wish, birthday
  gift for someone else, motivational message, fan message, or advice/tips
- Pre-loaded occasion picker + a "who is it for" field (shown only for gifts) + a
  400-character brief of what they want said
- Henri gets a **Video Orders** inbox (coach-only) showing paid orders; he uploads the
  finished MP4 there, which marks it delivered and due date is "paid date + 7 days"
- Member tracks status and downloads the finished video from the **My videos**
  section of their profile page once delivered (there's no separate videos page)
- Uploaded videos are stored outside the public `static/` folder and served only to
  the order's owner (ownership is checked on every download)

**Learn** (formerly "Tips")
- 19 training tips across Nutrition, Swim, Bike, Run, Mindset and Recovery
- Each tip supports an optional YouTube video embed (`video_url` on the tip) — add a
  real link from the INCENDO Training YouTube channel and it renders inline on the tip card
- A "My videos" section at the top of the page embeds the whole INCENDO Training
  YouTube channel's uploads feed (not just individual tips) — set the
  `YOUTUBE_CHANNEL_ID` env var to the channel's ID (its "UC..." ID from the
  channel's About page → Share channel → Copy channel ID) and it appears
  automatically; it's hidden with a "not connected yet" message until then

**Dashboard promos**
- "Today's session" card
- Ask Henri promo card
- Personal video promo card
- 1:1 coaching promo card — opens a pre-filled email to info@incendocoaching.com
  asking about the member's goal, race, current plan, and what they're struggling with

## Editing the starter plan content

The real plan content lives in `content/starter_plan.py` as plain Python data (not
buried in the database), so it's easy to review and change. Edit that file, then
re-run `python3 seed.py` — it rebuilds the starter plan's weeks/workouts from the
file every time, so your edits take effect immediately.

## Adding tip videos

Each tip can carry a `video_url` — just a normal YouTube link (`youtube.com/watch?v=...`
or `youtu.be/...`). Add/edit these in `seed.py`'s `_seed_tips()` function (or directly
in the database once you have a tip-editing admin page). The app converts it to an
embeddable player automatically.

## What's still placeholder / needs your input

1. **The "Ironman Full Build — 16 Week" library plan** is still a structural
   placeholder (generic session text), priced at R900. Send its real week-by-week
   content the same way you sent the starter plan and I'll load it in the same way.
2. **Tip videos** — no real YouTube links are loaded yet; send me the links for each
   tip (or tell me which tips should get which video) and I'll wire them in.
3. **Yoco live keys** — see "Setting up Yoco payments" above. The app works fully in
   test mode until you add your real secret key.
4. **Password reset / change password flow** — not built yet, worth adding before launch.
5. **Email notifications** — e.g. notifying a member by email when Henri replies, or
   when their video is ready. Not built yet; can add if wanted.
6. **Webhook signature verification** — accepts all Yoco webhooks until you give me
   a webhook signing secret to check against (see payments setup above).

## Project structure

```
incendo-training/
├── app.py                      # Flask app factory, CLI command for init-db
├── auth.py                     # signup/login/logout, login_required & coach_required decorators
├── main.py                     # dashboard, plans, tips, ask-henri, video orders, coach admin
├── payments.py                 # Yoco Checkout API wrapper (+ test-mode fallback)
├── payments_routes.py          # webhook, success/cancel redirects, mock checkout page
├── db.py                       # SQLite connection helpers
├── schema.sql                  # database schema
├── seed.py                     # creates Henri's account, loads real + placeholder plan content, tips
├── content/
│   └── starter_plan.py         # the real free 4-week plan content — edit this to update it
├── static/
│   ├── css/style.css           # brand styling
│   └── img/                    # logo, flame mark, favicon (from your uploaded assets)
└── templates/                  # Jinja templates (base layout + all pages)
```
