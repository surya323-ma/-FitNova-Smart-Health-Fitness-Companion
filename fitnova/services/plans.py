"""Personalised workout + diet plan generator (no external API needed)."""
from . import calculators as calc

GOALS = {
    "stay-fit": {"title": "Stay Fit", "icon": "🧘", "desc": "Maintain weight, build habits and stay energetic."},
    "fat-loss": {"title": "Fat Loss", "icon": "🔥", "desc": "Burn fat with HIIT + strength while keeping muscle."},
    "muscle-gain": {"title": "Muscle Gain", "icon": "💪", "desc": "Lean muscle growth with progressive overload."},
    "bulking": {"title": "Bulking", "icon": "🏋️", "desc": "Calorie surplus and heavy lifting to add size."},
    "endurance": {"title": "Endurance", "icon": "🏃", "desc": "Build stamina with running, cycling and cardio base."},
}

REST = ("Rest & Recover", [("Light Walking", 1, "20-30 min"), ("Stretching", 1, "10-15 min")])

WORKOUTS = {
    "fat-loss": [
        ("Full Body HIIT", [("Jumping Jacks", 3, "30 sec"), ("Burpees", 3, "10-15"), ("Mountain Climbers", 3, "30 sec"), ("Bodyweight Squats", 3, "15-20"), ("Push-ups", 3, "10-15"), ("Plank", 3, "30-45 sec")]),
        ("Cardio & Abs", [("Jog / Run", 1, "20-30 min"), ("Bicycle Crunches", 3, "15-20/side"), ("Russian Twists", 3, "15-20/side"), ("Leg Raises", 3, "12-15")]),
        ("Upper Body + Sprints", [("Push-ups", 3, "10-15"), ("Dumbbell Rows", 3, "12/side"), ("Shoulder Press", 3, "10-12"), ("Tricep Dips", 3, "10-15"), ("Sprints", 5, "30s on / 30s off")]),
        REST,
        ("Lower Body & Core", [("Squats", 3, "15-20"), ("Lunges", 3, "12/leg"), ("Glute Bridges", 3, "15"), ("Calf Raises", 3, "15-20"), ("Plank", 3, "45 sec")]),
        ("Cardio Mix", [("Skipping Rope", 4, "2 min"), ("Cycling", 1, "25 min"), ("Burpees", 3, "10")]),
        REST,
    ],
    "muscle-gain": [
        ("Push (Chest/Shoulders/Triceps)", [("Bench Press", 4, "8-10"), ("Incline Dumbbell Press", 3, "10-12"), ("Overhead Press", 3, "8-10"), ("Lateral Raises", 3, "12-15"), ("Tricep Pushdowns", 3, "12")]),
        ("Pull (Back/Biceps)", [("Pull-ups / Lat Pulldown", 4, "8-10"), ("Barbell Row", 4, "8-10"), ("Seated Cable Row", 3, "10-12"), ("Face Pulls", 3, "15"), ("Barbell Curls", 3, "10-12")]),
        ("Legs", [("Back Squat", 4, "8-10"), ("Romanian Deadlift", 3, "10"), ("Leg Press", 3, "12"), ("Leg Curl", 3, "12"), ("Calf Raises", 4, "15")]),
        REST,
        ("Upper Body Hypertrophy", [("Dumbbell Bench Press", 3, "10-12"), ("One-arm Row", 3, "10-12"), ("Arnold Press", 3, "10"), ("Hammer Curls", 3, "12"), ("Skull Crushers", 3, "12")]),
        ("Lower Body + Core", [("Front Squat", 3, "10"), ("Walking Lunges", 3, "12/leg"), ("Hip Thrust", 3, "12"), ("Hanging Leg Raise", 3, "12"), ("Plank", 3, "60 sec")]),
        REST,
    ],
    "bulking": [
        ("Chest & Triceps (Heavy)", [("Flat Bench Press", 5, "5"), ("Incline Press", 4, "6-8"), ("Dips", 3, "8-10"), ("Close-grip Bench", 3, "8")]),
        ("Back & Biceps (Heavy)", [("Deadlift", 4, "5"), ("Weighted Pull-ups", 4, "6-8"), ("T-Bar Row", 3, "8"), ("Barbell Curl", 3, "8-10")]),
        REST,
        ("Legs (Heavy)", [("Back Squat", 5, "5"), ("Leg Press", 4, "10"), ("Romanian Deadlift", 3, "8"), ("Calf Raises", 4, "12")]),
        ("Shoulders & Arms", [("Overhead Press", 4, "6-8"), ("Lateral Raises", 4, "12"), ("Rear Delt Fly", 3, "15"), ("Preacher Curl", 3, "10"), ("Rope Pushdown", 3, "12")]),
        ("Full Body Volume", [("Squat", 3, "8"), ("Bench Press", 3, "8"), ("Barbell Row", 3, "8"), ("Plank", 3, "60 sec")]),
        REST,
    ],
    "stay-fit": [
        ("Full Body Strength", [("Squats", 3, "12"), ("Push-ups", 3, "10-12"), ("Dumbbell Rows", 3, "12"), ("Plank", 3, "45 sec")]),
        ("Cardio", [("Brisk Walk / Jog", 1, "30 min"), ("Jumping Jacks", 3, "30 sec")]),
        ("Yoga & Mobility", [("Sun Salutation", 5, "rounds"), ("Cat-Cow", 2, "10"), ("Downward Dog Hold", 3, "30 sec"), ("Child's Pose", 2, "1 min")]),
        REST,
        ("Full Body Circuit", [("Lunges", 3, "12/leg"), ("Shoulder Press", 3, "10"), ("Glute Bridges", 3, "15"), ("Bicycle Crunches", 3, "15")]),
        ("Outdoor Activity", [("Cycling / Sports / Hike", 1, "45-60 min")]),
        REST,
    ],
    "endurance": [
        ("Easy Run", [("Easy Run (conversational pace)", 1, "30-40 min")]),
        ("Strength for Runners", [("Squats", 3, "12"), ("Single-leg Deadlift", 3, "10/leg"), ("Calf Raises", 3, "20"), ("Plank", 3, "60 sec")]),
        ("Intervals", [("Warm-up Jog", 1, "10 min"), ("400m Repeats", 6, "90 sec rest"), ("Cool-down", 1, "10 min")]),
        REST,
        ("Tempo Run", [("Tempo Run", 1, "25-30 min")]),
        ("Cross-training", [("Cycling or Swimming", 1, "45 min"), ("Stretching", 1, "15 min")]),
        ("Long Run", [("Long Slow Run", 1, "60-90 min")]),
    ],
}

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

MEALS = {
    "nonveg": {
        "Breakfast": ["Egg bhurji with 2 multigrain rotis", "Oats with milk, banana and almonds", "Besan chilla with curd"],
        "Lunch": ["Grilled chicken, dal, rice and salad", "Fish curry with brown rice and sabzi", "Rajma, rice and cucumber raita"],
        "Snack": ["Roasted chana and buttermilk", "Boiled eggs and fruit", "Greek yogurt with nuts"],
        "Dinner": ["Paneer/chicken tikka with sautéed veggies", "Vegetable dalia with egg whites", "2 rotis, mixed dal and sabzi"],
    },
    "veg": {
        "Breakfast": ["Paneer paratha (less oil) with curd", "Poha with peanuts and sprouts", "Moong dal chilla with mint chutney"],
        "Lunch": ["Rajma/chole, rice and salad", "Paneer bhurji, 2 rotis and dal", "Soya chunk pulao with raita"],
        "Snack": ["Roasted makhana", "Sprouts chaat", "Peanut butter toast and milk"],
        "Dinner": ["Dal, 2 rotis, sabzi and salad", "Tofu/paneer stir-fry with quinoa", "Vegetable khichdi with curd"],
    },
    "vegan": {
        "Breakfast": ["Oats with soy milk, chia and fruit", "Besan chilla with veggies", "Tofu scramble with toast"],
        "Lunch": ["Chickpea curry, rice and salad", "Soya chunk pulao", "Lentil soup with millet roti"],
        "Snack": ["Roasted chana", "Fruit with peanut butter", "Hummus with carrot sticks"],
        "Dinner": ["Tofu stir-fry with brown rice", "Dal, roti and sabzi", "Vegetable quinoa bowl"],
    },
}

GOAL_TIPS = {
    "fat-loss": ["Aim for 7-10k steps daily on top of workouts.", "Keep protein high to preserve muscle.", "Sleep 7-8 hours; poor sleep raises hunger."],
    "muscle-gain": ["Progressively add weight or reps every week.", "Eat protein within 2 hours after training.", "Rest days are when muscle grows."],
    "bulking": ["Eat in a controlled surplus; gain 0.25-0.5 kg/week.", "Prioritise compound lifts.", "Track weight weekly and adjust calories."],
    "stay-fit": ["Consistency beats intensity.", "Mix strength, cardio and mobility.", "Stay hydrated and sleep well."],
    "endurance": ["Increase weekly mileage by max 10%.", "Eat enough carbs around long sessions.", "Do not skip easy days."],
}

OVERVIEW = {
    "fat-loss": "HIIT plus strength training to maximise calorie burn while preserving lean muscle.",
    "muscle-gain": "A push/pull/legs split focused on progressive overload and recovery.",
    "bulking": "Heavy compound lifting with a calorie surplus to add size and strength.",
    "stay-fit": "A balanced mix of strength, cardio and mobility to keep you healthy.",
    "endurance": "A running-based programme building aerobic base, speed and stamina.",
}


def _scale_sets(sets, experience):
    if sets <= 1:
        return sets
    delta = {"beginner": -1, "intermediate": 0, "advanced": 1}.get(experience, 0)
    return max(2, sets + delta)


def generate_plan(profile):
    """profile: dict-like with goal, weight_kg, height_cm, age, gender, activity_level, experience, diet_pref."""
    goal = profile.get("goal") or "stay-fit"
    if goal not in GOALS:
        goal = "stay-fit"
    experience = profile.get("experience") or "beginner"
    pref = profile.get("diet_pref") or "nonveg"
    pref = pref if pref in MEALS else "nonveg"

    schedule = []
    for day, (focus, exercises) in zip(DAYS, WORKOUTS[goal]):
        schedule.append({
            "day": day, "focus": focus, "rest": focus == "Rest & Recover",
            "exercises": [{"name": n, "sets": _scale_sets(s, experience) if focus != "Rest & Recover" else s, "reps": r}
                          for n, s, r in exercises],
        })

    bmr_v = calc.bmr(profile.get("weight_kg"), profile.get("height_cm"), profile.get("age"), profile.get("gender"))
    tdee_v = calc.tdee(bmr_v, profile.get("activity_level"))
    calories = calc.calorie_target(tdee_v, goal) or 2000
    macros = calc.macro_targets(calories, goal)

    split = {"Breakfast": 0.25, "Lunch": 0.35, "Snack": 0.15, "Dinner": 0.25}
    meals = [{"title": t, "kcal": round(calories * split[t]), "options": MEALS[pref][t]} for t in split]

    return {
        "goal": goal, "goal_title": GOALS[goal]["title"],
        "workout": {"overview": OVERVIEW[goal], "schedule": schedule},
        "diet": {"overview": f"{calories} kcal/day tailored to your body stats and {GOALS[goal]['title'].lower()} goal.",
                 "calories": calories, "macros": macros, "meals": meals},
        "tips": GOAL_TIPS[goal], "bmr": bmr_v, "tdee": tdee_v,
    }
