"""
Real content for the INCENDO free 4-week Beginner Triathlon Starter Plan,
transcribed from the user-provided source document:
"INCENDO_Beginner_Triathlon_Free_4_Week_Starter_Premium_Time_Format_Final.pdf"

Structure mirrors the schema: plan-level intro content, then weeks, each with
an intro + 7 days of sessions (day_of_week: 1=Mon ... 7=Sun), then a weekly
footer (nutrition / recovery / coaching lesson). A plan-level closing section
("after the four weeks") is included too.
"""

PLAN = {
    "title": "INCENDO Free 4-Week Starter Plan",
    "description": "A free four-week introduction to structured triathlon training — "
                   "swim, bike, run, strength and recovery, designed to build a consistent "
                   "weekly rhythm before stepping into a longer programme.",
    "discipline": "Triathlon",
    "duration_weeks": 4,
    "level": "Beginner",
    "is_starter_plan": 1,
    "is_free": 1,
    "tagline": "SWIM | BIKE | RUN | STRENGTH | RECOVER",
    "welcome_heading": "WELCOME — START WHERE YOU ARE",
    "welcome_body": (
        "This free four-week plan gives you a taste of structured triathlon training. "
        "The goal is to introduce a consistent weekly rhythm, build comfort in each "
        "discipline and learn how easy training should feel. It is deliberately modest: "
        "finish the month more confident, not exhausted."
    ),
    "who_for": (
        "Newer triathletes who can comfortably walk and do some easy exercise.\n"
        "People who want to try the INCENDO training style before choosing a longer programme.\n"
        "Athletes with no current pain or medical restriction that would make exercise unsafe."
    ),
    "who_not_for": (
        "This is not a four-week shortcut to completing a triathlon. It does not develop "
        "sufficient endurance for a full event. If you are starting from zero, progress more "
        "gradually and consider medical advice. Use a longer plan and/or individual coaching "
        "for race preparation."
    ),
    "effort_guide": [
        {"rpe": "2–3", "feel": "Very easy / easy", "talk_test": "Comfortable full sentences"},
        {"rpe": "4", "feel": "Steady but controlled", "talk_test": "Full sentences, breathing deeper"},
        {"rpe": "5+", "feel": "Too hard for most of this sample", "talk_test": "Ease off or take a walk break"},
    ],
    "nutrition_tips": (
        "Eat regular meals with carbohydrate, protein, healthy fats, fruit and vegetables. Carbohydrate supports training.\n"
        "For sessions lasting 1h to 1h 30min, practice fueling rather than waiting until you feel depleted. Start modestly (roughly 30–45 g carbohydrate/hour) and adjust to tolerance.\n"
        "Drink to thirst; adapt to heat and humidity. Avoid overdrinking.\n"
        "Sleep consistently, keep easy sessions easy and take the rest day seriously.\n"
        "No supplement is required for this four-week sample. Practice with familiar foods and drink."
    ),
    "after_plan_heading": "AFTER THE FOUR WEEKS",
    "after_plan_body": (
        "If you completed the month consistently, you have built a starting routine, not race "
        "readiness. The next block should gradually increase training time, add more structured "
        "swimming and cycling, extend your long ride and run/walk, introduce bricks, and include "
        "planned recovery weeks."
    ),
    "next_steps_body": (
        "Choose a longer programme based on your current fitness and how you felt during these "
        "four weeks. Do not skip ahead simply because you completed the sample. A longer runway "
        "gives you time to build healthy, durable fitness."
    ),
    "next_steps_list": (
        "Gradual weekly progression and scheduled recovery.\n"
        "Swim technique and supervised open-water skills.\n"
        "Bike handling, endurance and fueling practice.\n"
        "Progressive run/walk endurance and brick sessions.\n"
        "Race-specific equipment, nutrition, pacing and transition rehearsal."
    ),
    "disclaimer": (
        "This free plan is general educational content, not individual coaching or medical "
        "advice. Exercise and open-water swimming carry risks. Use a plan appropriate to your "
        "fitness, follow safety instructions and modify or stop training when needed. Results "
        "are not guaranteed."
    ),
}

# Shared rest-day text (identical every Monday in the source document)
_REST_DAY_DESC = (
    "Take a full rest day from structured training. Optional gentle walk or 10-15 minutes of "
    "comfortable mobility only if it helps you feel better. Do not turn the rest day into "
    "another workout."
)
_REST_DAY_CUE = (
    "Use the day to recover and prepare: prioritise sleep, eat regular balanced meals, hydrate "
    "normally, check your bike and equipment, review the week ahead, and reflect on any soreness "
    "or fatigue. If you feel unusually tired or unwell, keep the day restful."
)
_NO_SESSION_DESC = (
    "No session is listed for today. Keep the day free of structured training and use it for "
    "recovery as needed."
)

WEEKS = [
    {
        "week_number": 1,
        "focus": "START SIMPLE",
        "intro_body": "Build the habit of moving in all three disciplines. Keep effort easy and finish each session with energy left.",
        "nutrition_note": "Eat regular meals and drink water throughout the day. No special training products are needed.",
        "recovery_note": "Keep the first week light. Notice how you feel the day after each session and protect your rest days.",
        "coaching_lesson": "Your first goal is simply to try all three disciplines. Relaxed consistency comes before fitness.",
        "days": [
            {"day": 1, "discipline": "Rest", "title": "Rest day", "description": _REST_DAY_DESC, "coach_cue": _REST_DAY_CUE},
            {"day": 2, "discipline": "Swim", "title": "Swim 35 min", "duration_minutes": 35,
             "description": "5 min easy warm-up. 6 x 25 m relaxed swim (rest 20-30 sec). 4 x 25 m focusing on long, relaxed exhalation underwater. 5 min easy cool-down. Adjust distances to your pool; rest whenever technique slips. Swim in a supervised pool or lifeguarded venue while you're building confidence — save open water for once you're comfortable sighting and swimming in a wetsuit.",
             "coach_cue": "Skill first: calm breathing and relaxed movement."},
            {"day": 3, "discipline": "Bike", "title": "Bike 45 min", "duration_minutes": 45,
             "description": "10 min easy warm-up. 25 min comfortable aerobic riding (RPE 2-4/10). 5 x 30 sec smooth higher-cadence spinning with 90 sec easy between. 5 min cool-down. Always wear a helmet, check your brakes and tyres before you roll out, and ride routes you know well while you're finding your bike legs.",
             "coach_cue": "Keep it conversational. Smooth pedal strokes, no hard surges."},
            {"day": 4, "discipline": "Run", "title": "Run/walk 30 min + optional strength 15 min", "duration_minutes": 30,
             "description": "5 min brisk walk. Repeat 6 x (2 min easy jog + 2 min walk). 5 min easy walk to finish. Optional strength: sit-to-stand, calf raises, hip hinge and dead bug, 2 easy sets.",
             "coach_cue": "Use the walk breaks from the start. Jog only at a pace you can control."},
            {"day": 5, "discipline": "None", "title": "No session scheduled", "description": _NO_SESSION_DESC, "coach_cue": None},
            {"day": 6, "discipline": "Bike", "title": "Bike 1h", "duration_minutes": 60,
             "description": "10 min easy. 40 min steady easy ride on a safe route. 10 min cool-down. Practice drinking from a bottle only if safe and familiar.",
             "coach_cue": "Choose a safe route and practice awareness, braking and predictable riding."},
            {"day": 7, "discipline": "Recover", "title": "Optional easy walk 20-30 min",
             "description": "Take a relaxed walk or rest. This is optional and should not create fatigue.",
             "coach_cue": "Recovery is training too."},
        ],
    },
    {
        "week_number": 2,
        "focus": "REPEAT & BUILD CONFIDENCE",
        "intro_body": "Repeat familiar sessions and make a small increase. Do not increase speed and duration together.",
        "nutrition_note": "Include carbohydrate in your normal meals and a source of protein across the day. Drink regularly.",
        "recovery_note": "Leave a day between harder-feeling activities. If your legs feel unusually heavy, shorten the next session.",
        "coaching_lesson": "RPE 2-3 should feel easy. You should be able to speak in full sentences.",
        "days": [
            {"day": 1, "discipline": "Rest", "title": "Rest day", "description": _REST_DAY_DESC, "coach_cue": _REST_DAY_CUE},
            {"day": 2, "discipline": "Swim", "title": "Swim 40 min", "duration_minutes": 40,
             "description": "5 min easy. 8 x 25 m relaxed swimming with 20-30 sec rest. 4 x 25 m drill choice (side-kick balance, fingertip drag or catch-up only if comfortable). 5 min easy cool-down.",
             "coach_cue": "Rest generously. Drills should help, not make you tense."},
            {"day": 3, "discipline": "Bike", "title": "Bike 50 min", "duration_minutes": 50,
             "description": "10 min warm-up. 25 min easy aerobic riding. 4 x 2 min slightly firmer steady effort (RPE 4-5) with 3 min easy between. 5 min cool-down.",
             "coach_cue": "The firm efforts are controlled, not intervals to exhaustion. Skip them if tired."},
            {"day": 4, "discipline": "Run", "title": "Run/walk 35 min + optional strength 20 min", "duration_minutes": 35,
             "description": "5 min brisk walk. Repeat 7 x (2 min easy jog + 2 min walk). 2 min easy walk to finish. Optional strength: squat/sit-to-stand, step-up, calf raise, row, side plank (2 controlled sets).",
             "coach_cue": "If breathing gets uncomfortable, slow down or extend the walk."},
            {"day": 5, "discipline": "None", "title": "No session scheduled", "description": _NO_SESSION_DESC, "coach_cue": None},
            {"day": 6, "discipline": "Bike", "title": "Bike 1h 10min", "duration_minutes": 70,
             "description": "10 min easy. 50 min comfortable aerobic ride. 6 x 30 sec smooth higher-cadence spinning with 90 sec easy between. 10 min cool-down.",
             "coach_cue": "Stay seated, relaxed and in control. This one's about time on the bike, not effort — RPE 2-4 throughout."},
            {"day": 7, "discipline": "Recover", "title": "Recovery 20-30 min walk or rest",
             "description": "Choose rest or an easy walk. Gentle mobility is optional.",
             "coach_cue": "Check how you feel before starting the next week."},
        ],
    },
    {
        "week_number": 3,
        "focus": "GENTLE ENDURANCE",
        "intro_body": "Add a little time to the aerobic work and practice fueling for longer training. Keep all sessions sustainable.",
        "nutrition_note": "For the longer sessions, practice fueling rather than waiting until you feel depleted. Carry water and use familiar foods and drink.",
        "recovery_note": "If fatigue is accumulating, take complete rest on Sunday. Notice sleep, mood, soreness and appetite.",
        "coaching_lesson": "The goal is good form and technique, not speed. Keep effort controlled and sustainable.",
        "days": [
            {"day": 1, "discipline": "Rest", "title": "Rest day", "description": _REST_DAY_DESC, "coach_cue": _REST_DAY_CUE},
            {"day": 2, "discipline": "Swim", "title": "Swim 45 min", "duration_minutes": 45,
             "description": "5 min easy. 4 x 25 m relaxed. 6 x 50 m steady-easy (rest 20-40 sec, shorten distance if needed). 4 x 25 m focus on quiet breathing and smooth strokes. 5 min cool-down.",
             "coach_cue": "The goal is to keep good form and technique, not race the clock."},
            {"day": 3, "discipline": "Bike", "title": "Bike 55 min", "duration_minutes": 55,
             "description": "10 min easy. 35 min comfortable aerobic riding. 5 x 1 min steady cadence with 2 min easy between. 5 min cool-down.",
             "coach_cue": "Keep effort controlled; ride safely and avoid traffic risks."},
            {"day": 4, "discipline": "Run", "title": "Run/walk 40 min + optional strength 20 min", "duration_minutes": 40,
             "description": "5 min brisk walk. Repeat 8 x (2 min jog + 2 min walk). 3 min cool-down walk. Optional strength: 2 sets each of sit-to-stand/squat, hip hinge, step-up, calf raise, row, dead bug.",
             "coach_cue": "Use a jog/walk rhythm that leaves you feeling capable of another repetition."},
            {"day": 5, "discipline": "None", "title": "No session scheduled", "description": _NO_SESSION_DESC, "coach_cue": None},
            {"day": 6, "discipline": "Brick", "title": "Bike + brick 1h 30min", "duration_minutes": 90,
             "description": "Bike: 10 min easy, 1h steady conversational ride, 10 min cool-down. Transition calmly; then 10 min easy run/walk (1 min jog/1 min walk). Wear your helmet for the ride, and keep the transition unhurried — fumbling to save seconds isn't the goal today.",
             "coach_cue": "Brick: expect legs to feel different. Start slower than you think."},
            {"day": 7, "discipline": "Recover", "title": "Recovery 20-30 min easy walk or rest",
             "description": "Choose rest or a relaxed walk. If fatigue is accumulating, take complete rest.",
             "coach_cue": "Notice sleep, mood, soreness and appetite."},
        ],
    },
    {
        "week_number": 4,
        "focus": "CONSOLIDATE",
        "intro_body": "A slightly lighter week to absorb the first three weeks. Keep frequency but reduce total time and finish feeling fresh.",
        "nutrition_note": "Keep meals regular and familiar. Drink to thirst and avoid experimenting with products during this easy week.",
        "recovery_note": "Use this lighter week to absorb the first three weeks. Take Sunday fully off and notice how you feel.",
        "coaching_lesson": "Consolidate rather than chase progress. Celebrate consistency, not pace or distance.",
        "days": [
            {"day": 1, "discipline": "Rest", "title": "Rest day", "description": _REST_DAY_DESC, "coach_cue": _REST_DAY_CUE},
            {"day": 2, "discipline": "Swim", "title": "Swim 35 min", "duration_minutes": 35,
             "description": "5 min easy. 6 x 25 m relaxed. 4 x 25 m focus on breathing and body position. 5 min easy cool-down.",
             "coach_cue": "Keep the session calm and technique-led."},
            {"day": 3, "discipline": "Bike", "title": "Bike 40 min", "duration_minutes": 40,
             "description": "10 min easy. 25 min steady relaxed cycling. 4 x 30 sec smooth cadence lift with 90 sec easy. 5 min cool-down.",
             "coach_cue": "No hard efforts this week."},
            {"day": 4, "discipline": "Run", "title": "Run/walk 30 min + optional mobility 10-15 min", "duration_minutes": 30,
             "description": "5 min brisk walk. Repeat 6 x (2 min easy jog + 2 min walk). 1 min easy walk to finish. Optional gentle mobility.",
             "coach_cue": "If anything feels sore or unusually heavy, walk or rest."},
            {"day": 5, "discipline": "None", "title": "No session scheduled", "description": _NO_SESSION_DESC, "coach_cue": None},
            {"day": 6, "discipline": "Bike", "title": "Bike 55 min", "duration_minutes": 55,
             "description": "10 min easy. 35 min comfortable aerobic ride. 10 min cool-down.",
             "coach_cue": "Finish feeling like you could have continued."},
            {"day": 7, "discipline": "Rest", "title": "Rest", "description": "Take a full rest day. Reflect on what went well and choose one habit to carry into the next training block.",
             "coach_cue": "Celebrate consistency, not pace or distance."},
        ],
    },
]
