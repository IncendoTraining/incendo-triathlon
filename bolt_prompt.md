Build a web app called "INCENDO Triathlon" — a simple training platform for triathletes. Use your built-in database and authentication (Bolt Database / Supabase). This is a full spec; build all of it.

## Brand
- Name: INCENDO Triathlon. Tagline: "Ignite your journey."
- Palette: near-black background (#1f1e1e) for header, hero, and footer sections; white (#ffffff) content background; coral-red accent (#f2554e), darker coral (#d63f38) for hover states; off-white surface (#f7f6f5) for cards/panels; body text near-black (#1a1a1a).
- Typography: bold, condensed, uppercase headings (Helvetica Neue / Arial, heavy weight, letter-spacing), normal-weight body text.
- Style reference: clean editorial fitness-brand look — think a printed training-plan document brought to the web. Headings have a bottom border. Tags/pills are small, uppercase, coral on a light coral background.

## Pages & features

### Public home page
Dark hero section with the tagline "Ignite your journey.", a short paragraph about INCENDO (free 4-week starter plan, training plan library, training tips, direct access to ask coach Henri questions), and two buttons: "Create your free account" (primary, coral) and "Log in" (ghost/outline). Below the hero, a 4-item feature grid: "Free 4-week starter plan", "Training plan library", "Ask Henri anything", "Progress you can see" — each a short card with a one-line description.

### Auth
- Sign up: name, email, password, confirm password. Validate: name required, valid email, password min 8 characters, passwords match, email not already registered. On success, log the user in and automatically enroll them in the free starter plan (see Data model below), then redirect to the dashboard with a welcome message.
- Log in: email + password.
- Log out.
- Store whether a user is "a coach" (boolean/role) — only one coach account should exist, see below.

### Dashboard (logged-in home)
- Welcome message with the user's name.
- "Your plans" section: cards for each plan the user has added, showing title, duration, and a progress bar (% of workouts completed / total workouts in that plan), linking to the plan detail page.
- "Latest tips" section: the 3 most recent training tips.
- "Ask Henri" section: the user's 3 most recent questions, each showing the question and, if answered, Henri's reply; otherwise "Awaiting Henri's reply…".

### Training plan library (`/plans`)
List of all training plans as cards: title, duration in weeks, level, short description, an "Add to profile" button (or "Added" if already added), and a "View plan" link. The free starter plan should be visually tagged "Free starter plan".

### Plan detail page (`/plans/:id`)
This is the most content-rich page — build it to closely match a real printed training-plan document:
1. **Plan hero**: tagline, title, duration/level, description, "Add to my profile" button if not yet added.
2. **Welcome/intro section** (only for the free starter plan, see content below): welcome heading + body, a two-column "Who should use this" (bullet list) / "Who this is not for" (paragraph), an "Effort guide" table (columns: RPE, How it feels, Talk test), and a "Nutrition & recovery quick tips" bullet list.
3. **Week-by-week sections**, one per week: heading "Week N — [focus]", an italic/muted one-line intro paragraph, then a table of that week's 7 days with columns: checkbox (only if user has added the plan), Day (Monday–Sunday), Discipline (as a small coral tag: Swim/Bike/Run/Rest/Brick/Recover/None), Session title, and Session details (description text, plus a highlighted "Coach's cue:" line in coral where present). Checking the box marks that workout complete for the logged-in user (persist this per-user, per-workout) and should visually strike through / fade that row. Below each week's table, a 3-column footer: Nutrition / Recovery / Coaching lesson (short notes).
4. **Closing section** (only for the free starter plan): "After the four weeks" heading + body, "Your next step" paragraph, "What a longer programme should include" bullet list, and a small muted disclaimer paragraph at the very bottom.

### Training tips (`/tips`)
List of tips (title, category tag, body), filterable by category via chip/pill buttons across the top ("All" plus one chip per distinct category).

### Ask Henri (`/ask-henri`)
A textarea form to submit a question to the coach. Below it, a list of the user's own past questions and Henri's replies (or "Awaiting Henri's reply…" if unanswered).

### Coach inbox (coach-only, e.g. `/coach/inbox`)
Only the designated coach account can access this (redirect everyone else away). Lists all members' questions (name, email, date, question text), filterable by Pending / Answered / All. A reply textarea under each unanswered question; submitting it saves the reply and marks the question answered, which then shows up for that member on their dashboard and Ask Henri page.

## Data model (adapt to your database's conventions)
- users: id, email, password (handled by your auth), name, is_coach (boolean), created_at
- training_plans: id, title, description, discipline, duration_weeks, level, is_starter_plan (boolean), is_free (boolean), tagline, welcome_heading, welcome_body, who_for (text), who_not_for (text), effort_guide (JSON array of {rpe, feel, talk_test}), nutrition_tips (text), after_plan_heading, after_plan_body, next_steps_body, next_steps_list (text), disclaimer, created_at
- plan_weeks: id, plan_id, week_number, focus, intro_body, nutrition_note, recovery_note, coaching_lesson
- workouts: id, week_id, day_of_week (1=Mon..7=Sun), discipline, title, description, coach_cue, duration_minutes
- user_plans: id, user_id, plan_id, started_at, status (join table — which plans a user added)
- workout_logs: id, user_id, workout_id, completed_at (which workouts a user has checked off)
- tips: id, title, body, category, created_at
- questions: id, user_id, question_text, status (pending/answered), created_at
- answers: id, question_id, body, answered_at

New users should be automatically inserted into user_plans for whichever plan has is_starter_plan = true, at signup time.

Only one user should have is_coach = true. Seed a coach account with email `henri@incendotraining.com` (I will change the password myself after setup — use a temporary password `changeme123` and remind me in your summary to change it).

## Seed data — the free 4-week starter plan (real content, use exactly as written)

Create one training_plans row with is_starter_plan = true, is_free = true, duration_weeks = 4, level = "Beginner", discipline = "Triathlon":

- title: "INCENDO Free 4-Week Starter Plan"
- description: "A free four-week introduction to structured triathlon training — swim, bike, run, strength and recovery, designed to build a consistent weekly rhythm before stepping into a longer programme."
- tagline: "SWIM | BIKE | RUN | STRENGTH | RECOVER"
- welcome_heading: "WELCOME — START WHERE YOU ARE"
- welcome_body: "This free four-week plan gives you a taste of structured triathlon training. The goal is to introduce a consistent weekly rhythm, build comfort in each discipline and learn how easy training should feel. It is deliberately modest: finish the month more confident, not exhausted."
- who_for (bullets): "Newer triathletes who can comfortably walk and do some easy exercise." / "People who want to try the INCENDO training style before choosing a longer programme." / "Athletes with no current pain or medical restriction that would make exercise unsafe."
- who_not_for: "This is not a four-week shortcut to completing a triathlon. It does not develop sufficient endurance for a full event. If you are starting from zero, progress more gradually and consider medical advice. Use a longer plan and/or individual coaching for race preparation."
- effort_guide:
  | RPE | How it feels | Talk test |
  |---|---|---|
  | 2–3 | Very easy / easy | Comfortable full sentences |
  | 4 | Steady but controlled | Full sentences, breathing deeper |
  | 5+ | Too hard for most of this sample | Ease off or take a walk break |
- nutrition_tips (bullets): "Eat regular meals with carbohydrate, protein, healthy fats, fruit and vegetables. Carbohydrate supports training." / "For sessions lasting 1h to 1h 30min, practice fueling rather than waiting until you feel depleted. Start modestly (roughly 30–45 g carbohydrate/hour) and adjust to tolerance." / "Drink to thirst; adapt to heat and humidity. Avoid overdrinking." / "Sleep consistently, keep easy sessions easy and take the rest day seriously." / "No supplement is required for this four-week sample. Practice with familiar foods and drink."
- after_plan_heading: "AFTER THE FOUR WEEKS"
- after_plan_body: "If you completed the month consistently, you have built a starting routine, not race readiness. The next block should gradually increase training time, add more structured swimming and cycling, extend your long ride and run/walk, introduce bricks, and include planned recovery weeks."
- next_steps_body: "Choose a longer programme based on your current fitness and how you felt during these four weeks. Do not skip ahead simply because you completed the sample. A longer runway gives you time to build healthy, durable fitness."
- next_steps_list (bullets): "Gradual weekly progression and scheduled recovery." / "Swim technique and supervised open-water skills." / "Bike handling, endurance and fueling practice." / "Progressive run/walk endurance and brick sessions." / "Race-specific equipment, nutrition, pacing and transition rehearsal."
- disclaimer: "This free plan is general educational content, not individual coaching or medical advice. Exercise and open-water swimming carry risks. Use a plan appropriate to your fitness, follow safety instructions and modify or stop training when needed. Results are not guaranteed."

**Shared text** used across multiple days:
- REST_DAY_DESC: "Take a full rest day from structured training. Optional gentle walk or 10-15 minutes of comfortable mobility only if it helps you feel better. Do not turn the rest day into another workout."
- REST_DAY_CUE: "Use the day to recover and prepare: prioritise sleep, eat regular balanced meals, hydrate normally, check your bike and equipment, review the week ahead, and reflect on any soreness or fatigue. If you feel unusually tired or unwell, keep the day restful."
- NO_SESSION_DESC: "No session is listed for today. Keep the day free of structured training and use it for recovery as needed."

**Week 1 — START SIMPLE**
intro_body: "Build the habit of moving in all three disciplines. Keep effort easy and finish each session with energy left."
nutrition_note: "Eat regular meals and drink water throughout the day. No special training products are needed."
recovery_note: "Keep the first week light. Notice how you feel the day after each session and protect your rest days."
coaching_lesson: "Your first goal is simply to try all three disciplines. Relaxed consistency comes before fitness."
Days:
1. Rest — "Rest day" — REST_DAY_DESC — cue: REST_DAY_CUE
2. Swim — "Swim 35 min" (35 min) — "5 min easy warm-up. 6 x 25 m relaxed swim (rest 20-30 sec). 4 x 25 m focusing on long, relaxed exhalation underwater. 5 min easy cool-down. Adjust distances to your pool; rest whenever technique slips." — cue: "Skill first: calm breathing and relaxed movement."
3. Bike — "Bike 45 min" (45 min) — "10 min easy warm-up. 25 min comfortable aerobic riding (RPE 2-4/10). 5 x 30 sec smooth higher-cadence spinning with 90 sec easy between. 5 min cool-down." — cue: "Keep it conversational. Smooth pedal strokes, no hard surges."
4. Run — "Run/walk 30 min + optional strength 15 min" (30 min) — "5 min brisk walk. Repeat 6 x (2 min easy jog + 2 min walk). 5 min easy walk to finish. Optional strength: sit-to-stand, calf raises, hip hinge and dead bug, 2 easy sets." — cue: "Use the walk breaks from the start. Jog only at a pace you can control."
5. None — "No session scheduled" — NO_SESSION_DESC — no cue
6. Bike — "Bike 1h" (60 min) — "10 min easy. 40 min steady easy ride on a safe route. 10 min cool-down. Practice drinking from a bottle only if safe and familiar." — cue: "Choose a safe route and practice awareness, braking and predictable riding."
7. Recover — "Optional easy walk 20-30 min" — "Take a relaxed walk or rest. This is optional and should not create fatigue." — cue: "Recovery is training too."

**Week 2 — REPEAT & BUILD CONFIDENCE**
intro_body: "Repeat familiar sessions and make a small increase. Do not increase speed and duration together."
nutrition_note: "Include carbohydrate in your normal meals and a source of protein across the day. Drink regularly."
recovery_note: "Leave a day between harder-feeling activities. If your legs feel unusually heavy, shorten the next session."
coaching_lesson: "RPE 2-3 should feel easy. You should be able to speak in full sentences."
Days:
1. Rest — "Rest day" — REST_DAY_DESC — cue: REST_DAY_CUE
2. Swim — "Swim 40 min" (40 min) — "5 min easy. 8 x 25 m relaxed swimming with 20-30 sec rest. 4 x 25 m drill choice (side-kick balance, fingertip drag or catch-up only if comfortable). 5 min easy cool-down." — cue: "Rest generously. Drills should help, not make you tense."
3. Bike — "Bike 50 min" (50 min) — "10 min warm-up. 30 min easy aerobic riding. 6 x 30 sec cadence lift (smooth, not sprinting) with 90 sec easy. 5 min cool-down." — cue: "Stay seated, relaxed and in control. RPE 2-4."
4. Run — "Run/walk 35 min + optional strength 20 min" (35 min) — "5 min brisk walk. Repeat 7 x (2 min easy jog + 2 min walk). 2 min easy walk to finish. Optional strength: squat/sit-to-stand, step-up, calf raise, row, side plank (2 controlled sets)." — cue: "If breathing gets uncomfortable, slow down or extend the walk."
5. None — "No session scheduled" — NO_SESSION_DESC — no cue
6. Bike — "Bike 1h 10min" (70 min) — "10 min easy. 50 min comfortable aerobic ride. During the middle, practice 4 x 2 min slightly firmer steady effort (RPE 4-5) with 3 min easy between. 10 min cool-down." — cue: "The firm efforts are controlled, not intervals to exhaustion. Skip them if tired."
7. Recover — "Recovery 20-30 min walk or rest" — "Choose rest or an easy walk. Gentle mobility is optional." — cue: "Check how you feel before starting the next week."

**Week 3 — GENTLE ENDURANCE**
intro_body: "Add a little time to the aerobic work and practice fueling for longer training. Keep all sessions sustainable."
nutrition_note: "For the longer sessions, practice fueling rather than waiting until you feel depleted. Carry water and use familiar foods and drink."
recovery_note: "If fatigue is accumulating, take complete rest on Sunday. Notice sleep, mood, soreness and appetite."
coaching_lesson: "The goal is good form and technique, not speed. Keep effort controlled and sustainable."
Days:
1. Rest — "Rest day" — REST_DAY_DESC — cue: REST_DAY_CUE
2. Swim — "Swim 45 min" (45 min) — "5 min easy. 4 x 25 m relaxed. 6 x 50 m steady-easy (rest 20-40 sec, shorten distance if needed). 4 x 25 m focus on quiet breathing and smooth strokes. 5 min cool-down." — cue: "The goal is to keep good form and technique, not race the clock."
3. Bike — "Bike 55 min" (55 min) — "10 min easy. 35 min comfortable aerobic riding. 5 x 1 min steady cadence with 2 min easy between. 5 min cool-down." — cue: "Keep effort controlled; ride safely and avoid traffic risks."
4. Run — "Run/walk 40 min + optional strength 20 min" (40 min) — "5 min brisk walk. Repeat 8 x (2 min jog + 2 min walk). 3 min cool-down walk. Optional strength: 2 sets each of sit-to-stand/squat, hip hinge, step-up, calf raise, row, dead bug." — cue: "Use a jog/walk rhythm that leaves you feeling capable of another repetition."
5. None — "No session scheduled" — NO_SESSION_DESC — no cue
6. Brick — "Bike + brick 1h 20min" (80 min) — "Bike: 10 min easy, 1h steady conversational ride, 10 min cool-down. Transition calmly; then 10 min easy run/walk (1 min jog/1 min walk)." — cue: "Brick: expect legs to feel different. Start slower than you think."
7. Recover — "Recovery 20-30 min easy walk or rest" — "Choose rest or a relaxed walk. If fatigue is accumulating, take complete rest." — cue: "Notice sleep, mood, soreness and appetite."

**Week 4 — CONSOLIDATE**
intro_body: "A slightly lighter week to absorb the first three weeks. Keep frequency but reduce total time and finish feeling fresh."
nutrition_note: "Keep meals regular and familiar. Drink to thirst and avoid experimenting with products during this easy week."
recovery_note: "Use this lighter week to absorb the first three weeks. Take Sunday fully off and notice how you feel."
coaching_lesson: "Consolidate rather than chase progress. Celebrate consistency, not pace or distance."
Days:
1. Rest — "Rest day" — REST_DAY_DESC — cue: REST_DAY_CUE
2. Swim — "Swim 35 min" (35 min) — "5 min easy. 6 x 25 m relaxed. 4 x 25 m focus on breathing and body position. 5 min easy cool-down." — cue: "Keep the session calm and technique-led."
3. Bike — "Bike 40 min" (40 min) — "10 min easy. 25 min steady relaxed cycling. 4 x 30 sec smooth cadence lift with 90 sec easy. 5 min cool-down." — cue: "No hard efforts this week."
4. Run — "Run/walk 30 min + optional mobility 10-15 min" (30 min) — "5 min brisk walk. Repeat 6 x (2 min easy jog + 2 min walk). 1 min easy walk to finish. Optional gentle mobility." — cue: "If anything feels sore or unusually heavy, walk or rest."
5. None — "No session scheduled" — NO_SESSION_DESC — no cue
6. Bike — "Bike 55 min" (55 min) — "10 min easy. 35 min comfortable aerobic ride. 10 min cool-down." — cue: "Finish feeling like you could have continued."
7. Rest — "Rest" — "Take a full rest day. Reflect on what went well and choose one habit to carry into the next training block." — cue: "Celebrate consistency, not pace or distance."

## Also seed
- One additional placeholder training plan for the library: title "Ironman Full Build — 16 Week (sample)", duration_weeks 16, level "Intermediate", is_starter_plan false, is_free false, description noting it's a placeholder structure to be replaced with real coaching content later. Give it 16 weeks each with a simple rotating Swim/Bike/Run/Rest pattern and generic placeholder session text, clearly not meant to be final content.
- 5 training tips across categories Nutrition, Swim, Run, Mindset, Recovery (write reasonable short fitness tips for a triathlon coaching app, 1-2 sentences each with a short punchy title).

## Important behavior notes
- Protect all logged-in pages (dashboard, plans, tips, ask-henri) — redirect to login if not authenticated.
- Protect the coach inbox so only the coach account can access it.
- Keep the design consistent across every page using the palette and typography above — this should feel like one cohesive branded product, not a generic template.
- Make sure workout-completion checkboxes and progress bars are per-user (each athlete's progress is private to them).
