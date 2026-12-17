"""Health maths: BMI, BMR, TDEE, macros, calories burned, etc."""

ACTIVITY_LEVELS = {
    "sedentary": ("Sedentary (desk job, little exercise)", 1.2),
    "light": ("Lightly active (1-3 days/week)", 1.375),
    "moderate": ("Moderately active (3-5 days/week)", 1.55),
    "active": ("Very active (6-7 days/week)", 1.725),
    "athlete": ("Athlete (twice a day training)", 1.9),
}

# MET values (Compendium of Physical Activities, rounded)
ACTIVITY_METS = {
    "Walking": 3.5, "Running": 9.8, "Cycling": 7.5, "Swimming": 6.0,
    "Yoga": 2.8, "Strength Training": 5.0, "HIIT": 8.0, "Cardio": 7.0,
    "Sports": 7.0, "Stretching": 2.3, "Dancing": 5.0, "Skipping Rope": 11.0,
}

GOAL_CALORIE_ADJUST = {"fat-loss": -0.20, "stay-fit": 0.0, "muscle-gain": 0.10,
                       "bulking": 0.18, "endurance": 0.05}

GOAL_MACROS = {  # protein / carbs / fats share of calories
    "fat-loss": (0.35, 0.35, 0.30), "stay-fit": (0.25, 0.50, 0.25),
    "muscle-gain": (0.30, 0.45, 0.25), "bulking": (0.25, 0.50, 0.25),
    "endurance": (0.20, 0.55, 0.25),
}


def bmi(weight_kg, height_cm):
    if not weight_kg or not height_cm:
        return None
    return round(weight_kg / ((height_cm / 100) ** 2), 1)


def bmi_category(value):
    if value is None:
        return "Unknown"
    if value < 18.5:
        return "Underweight"
    if value < 25:
        return "Normal"
    if value < 30:
        return "Overweight"
    return "Obese"


def bmr(weight_kg, height_cm, age, gender):
    """Mifflin-St Jeor equation."""
    if not all([weight_kg, height_cm, age]):
        return None
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return round(base + (5 if gender == "male" else -161))


def tdee(bmr_value, activity_level):
    if bmr_value is None:
        return None
    factor = ACTIVITY_LEVELS.get(activity_level, ACTIVITY_LEVELS["moderate"])[1]
    return round(bmr_value * factor)


def calorie_target(tdee_value, goal):
    if tdee_value is None:
        return None
    target = round(tdee_value * (1 + GOAL_CALORIE_ADJUST.get(goal, 0)))
    return max(target, 1200)


def macro_targets(calories, goal):
    if not calories:
        return None
    p, c, f = GOAL_MACROS.get(goal, GOAL_MACROS["stay-fit"])
    return {"protein": round(calories * p / 4), "carbs": round(calories * c / 4),
            "fats": round(calories * f / 9)}


def body_fat_estimate(bmi_value, age, gender):
    """Deurenberg formula (rough estimate)."""
    if bmi_value is None or not age:
        return None
    sex = 1 if gender == "male" else 0
    return round(max(1.2 * bmi_value + 0.23 * age - 10.8 * sex - 5.4, 3), 1)


def ideal_weight(height_cm, gender):
    """Devine formula."""
    if not height_cm:
        return None
    inches_over_5ft = max(height_cm / 2.54 - 60, 0)
    return round((50 if gender == "male" else 45.5) + 2.3 * inches_over_5ft, 1)


def healthy_weight_range(height_cm):
    if not height_cm:
        return None
    m2 = (height_cm / 100) ** 2
    return round(18.5 * m2, 1), round(24.9 * m2, 1)


def water_goal(weight_kg):
    return int(round((weight_kg or 70) * 35, -2)) if weight_kg else 2500


def calories_burned(activity_type, minutes, weight_kg):
    met = ACTIVITY_METS.get(activity_type, 5.0)
    return int(round(met * (weight_kg or 70) * (minutes / 60)))


def weeks_to_goal(current, target, goal):
    """Estimate weeks using a safe 0.5 kg/week (loss) or 0.25 kg/week (gain)."""
    if not current or not target or current == target:
        return 0
    rate = 0.5 if target < current else 0.25
    return round(abs(current - target) / rate)
