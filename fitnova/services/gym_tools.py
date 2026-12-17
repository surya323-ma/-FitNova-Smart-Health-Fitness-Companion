"""Gym tools: equipment selection, exercise guide filtering, routine builder, 1RM + plate calculators."""
from datetime import date

from .exercise_data import BY_ID, EQUIPMENT, EXERCISES, MUSCLES

LEVELS = ["beginner", "intermediate", "advanced"]

SCHEMES = {  # sets, reps, rest(seconds)
    "fat-loss": (3, "12-15", 45), "stay-fit": (3, "10-12", 60), "muscle-gain": (4, "8-12", 75),
    "bulking": (5, "5-8", 120), "endurance": (3, "15-20", 30),
}
HOLDS = {"plank": "30-45 sec", "downward-dog": "5 breaths", "treadmill-run": "20 min", "jump-rope": "3 x 1 min"}

SPLITS = {
    "full": [["legs", "chest", "back", "core"], ["legs", "shoulders", "back", "core"], ["glutes", "chest", "back", "core"]],
    "upper_lower": [["chest", "back", "shoulders", "biceps", "triceps"], ["legs", "glutes", "core"]] * 2,
    "ppl": [["chest", "shoulders", "triceps"], ["back", "biceps", "core"], ["legs", "glutes", "core"]] * 2,
}
DAY_SLOTS = {2: ["Monday", "Thursday"], 3: ["Monday", "Wednesday", "Friday"], 4: ["Monday", "Tuesday", "Thursday", "Friday"],
             5: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], 6: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]}

GUIDE_KEYWORDS = [  # (keyword in plan exercise name, guide id)
    ("push-up", "push-up"), ("pushup", "push-up"), ("bench press", "bench-press"), ("goblet", "goblet-squat"),
    ("back squat", "barbell-squat"), ("front squat", "barbell-squat"), ("squat", "squat"), ("lunge", "lunge"),
    ("plank", "plank"), ("glute bridge", "glute-bridge"), ("hip thrust", "glute-bridge"), ("mountain climber", "mountain-climber"),
    ("crunch", "crunch"), ("leg raise", "leg-raise"), ("calf", "calf-raise"), ("skipping", "jump-rope"), ("jump rope", "jump-rope"),
    ("barbell curl", "barbell-curl"), ("curl", "dumbbell-curl"), ("arnold", "dumbbell-press"), ("overhead press", "overhead-press"),
    ("shoulder press", "dumbbell-press"), ("row", "dumbbell-row"), ("romanian", "dumbbell-rdl"), ("single-leg deadlift", "dumbbell-rdl"),
    ("deadlift", "deadlift"), ("pull-up", "pull-up"), ("pulldown", "lat-pulldown"), ("dips", "bench-dips"), ("pushdown", "cable-pushdown"),
    ("run", "treadmill-run"), ("jog", "treadmill-run"), ("sun salutation", "downward-dog"), ("downward dog", "downward-dog"),
]


def guide_id_for(name):
    n = (name or "").lower()
    for kw, gid in GUIDE_KEYWORDS:
        if kw in n:
            return gid
    return None


def owned(selected):
    return set(selected or []) | {"bodyweight"}


def can_do(ex, selected):
    return set(ex["equipment"]) <= owned(selected)


def missing(ex, selected):
    return [EQUIPMENT[e]["name"] for e in ex["equipment"] if e not in owned(selected)]


def search(selected=None, only_mine=False, muscle=None, level=None, q=None, equipment=None):
    out = []
    for ex in EXERCISES:
        if only_mine and not can_do(ex, selected):
            continue
        if muscle and ex["muscle"] != muscle:
            continue
        if level and ex["level"] != level:
            continue
        if equipment and equipment not in ex["equipment"]:
            continue
        if q:
            blob = f"{ex['name']} {ex['muscle']} {ex['secondary']}".lower()
            if q.lower() not in blob:
                continue
        out.append(ex)
    return out


def valid_equipment(ids):
    return [i for i in ids if i in EQUIPMENT and not EQUIPMENT[i].get("always")]


# ------------------------------------------------------------------ routine builder
def _pick(group, selected, exp_idx, goal, nth, used):
    pool = [e for e in EXERCISES if e["muscle"] == group and can_do(e, selected) and LEVELS.index(e["level"]) <= exp_idx + 0]
    if not pool:
        pool = [e for e in EXERCISES if e["muscle"] == group and can_do(e, selected) and LEVELS.index(e["level"]) <= exp_idx + 1]
    if not pool:
        return None
    loaded_first = goal in ("muscle-gain", "bulking")
    pool.sort(key=lambda e: ((e["equipment"] == ["bodyweight"]) == loaded_first, used.get(e["id"], 0), e["name"]))
    ex = pool[nth % len(pool)] if used.get(pool[0]["id"], 0) else pool[0]
    used[ex["id"]] = used.get(ex["id"], 0) + 1
    return ex


def _entry(ex, goal, experience):
    sets, reps, rest = SCHEMES.get(goal, SCHEMES["stay-fit"])
    sets += {"beginner": -1, "intermediate": 0, "advanced": 1}.get(experience, 0)
    sets = max(2, sets)
    return {"id": ex["id"], "name": ex["name"], "muscle": MUSCLES[ex["muscle"]], "image": ex["images"][0],
            "sets": 3 if ex["id"] in HOLDS else sets, "reps": HOLDS.get(ex["id"], reps), "rest": rest}


def build_routine(selected, goal="stay-fit", days=3, experience="beginner"):
    days = min(max(int(days), 2), 6)
    exp_idx = LEVELS.index(experience) if experience in LEVELS else 0
    split = "full" if days <= 3 else "upper_lower" if days == 4 else "ppl"
    used, schedule, skipped = {}, [], set()
    cardio_pool = [e for e in EXERCISES if e["muscle"] == "cardio" and can_do(e, selected)]
    for i, day in enumerate(DAY_SLOTS[days]):
        groups = SPLITS[split][i % len(SPLITS[split])]
        items = []
        for g in groups:
            ex = _pick(g, selected, exp_idx, goal, i, used)
            if ex:
                items.append(_entry(ex, goal, experience))
            else:
                skipped.add(MUSCLES[g])
        if goal in ("fat-loss", "endurance") and cardio_pool:
            items.append(_entry(cardio_pool[i % len(cardio_pool)], goal, experience))
        label = {"full": f"Full Body {chr(65 + i % 3)}", "upper_lower": "Upper Body" if i % 2 == 0 else "Lower Body & Core",
                 "ppl": ["Push", "Pull", "Legs & Core"][i % 3]}[split]
        schedule.append({"day": day, "focus": label, "exercises": items})
    return {"goal": goal, "days": days, "split": split, "experience": experience, "schedule": schedule,
            "skipped": sorted(skipped), "unlocked": sum(1 for e in EXERCISES if can_do(e, selected))}


# ------------------------------------------------------------------ calculators
def one_rep_max(weight, reps):
    """Average of Epley and Brzycki estimates, plus a training-percentage table."""
    if weight <= 0 or reps < 1 or reps > 30:
        return None
    epley = weight * (1 + reps / 30)
    brzycki = weight * 36 / (37 - reps) if reps < 37 else epley
    orm = round((epley + brzycki) / 2, 1) if reps > 1 else round(weight, 1)
    table = [{"pct": p, "kg": round(orm * p / 100, 1), "reps": r} for p, r in
             [(100, "1"), (95, "2"), (90, "3-4"), (85, "5-6"), (80, "7-8"), (75, "9-10"), (70, "11-12"), (60, "15+")]]
    return {"orm": orm, "epley": round(epley, 1), "brzycki": round(brzycki, 1), "table": table}


def plate_breakdown(target, bar=20.0, plates=(25, 20, 15, 10, 5, 2.5, 1.25)):
    if target < bar:
        return None
    per_side = (target - bar) / 2
    left, result = per_side, []
    for p in plates:
        n = int(left // p)
        if n:
            result.append({"plate": p, "count": n})
            left = round(left - n * p, 3)
    return {"per_side": round(per_side, 2), "plates": result, "left_over": round(left * 2, 2),
            "total": round(target - left * 2, 2)}


QUOTES = [
    "The only bad workout is the one that didn't happen.", "Small daily improvements lead to stunning results.",
    "Strength doesn't come from what you can do, it comes from overcoming what you thought you couldn't.",
    "Sweat is just fat crying.", "Your body can stand almost anything, it's your mind you have to convince.",
    "Don't wish for it, work for it.", "Discipline is choosing between what you want now and what you want most.",
    "Train like a beast, look like a beauty.", "One more rep. One more day. One more step.",
    "Fall in love with taking care of your body.", "Results happen over time, not overnight.",
    "Push yourself because no one else is going to do it for you.", "Today's pain is tomorrow's power.",
    "Consistency beats intensity.",
]


def quote_of_day():
    return QUOTES[date.today().toordinal() % len(QUOTES)]
