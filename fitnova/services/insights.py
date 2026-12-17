"""Streaks, badges, and dashboard aggregation."""
from datetime import date, timedelta

from .. import db


def today():
    return date.today().isoformat()


def active_dates(user_id):
    rows = db.query(
        """SELECT date FROM activity_logs WHERE user_id=? UNION
           SELECT date FROM weight_logs WHERE user_id=? UNION
           SELECT date FROM water_logs WHERE user_id=? UNION
           SELECT date FROM meal_logs WHERE user_id=? UNION
           SELECT date FROM workout_done WHERE user_id=?""", (user_id,) * 5)
    return {r["date"] for r in rows}


def streaks(user_id):
    days = active_dates(user_id)
    if not days:
        return 0, 0
    cur, d = 0, date.today()
    if d.isoformat() not in days:
        d -= timedelta(days=1)  # streak still alive until end of today
    while d.isoformat() in days:
        cur += 1
        d -= timedelta(days=1)
    best, run, prev = 0, 0, None
    for s in sorted(days):
        dt = date.fromisoformat(s)
        run = run + 1 if prev and (dt - prev).days == 1 else 1
        best = max(best, run)
        prev = dt
    return cur, best


def totals(user_id):
    one = lambda sql: db.query(sql, (user_id,), one=True)[0] or 0
    return {
        "minutes": one("SELECT SUM(minutes) FROM activity_logs WHERE user_id=?"),
        "workouts": one("SELECT COUNT(*) FROM activity_logs WHERE user_id=?"),
        "plan_days": one("SELECT COUNT(*) FROM workout_done WHERE user_id=?"),
        "weights": one("SELECT COUNT(*) FROM weight_logs WHERE user_id=?"),
        "meals": one("SELECT COUNT(*) FROM meal_logs WHERE user_id=?"),
        "water_days": one("SELECT COUNT(DISTINCT date) FROM water_logs WHERE user_id=?"),
    }


BADGES = [
    ("first-step", "🚀", "First Step", "Log your first activity", lambda t, s, w: t["workouts"] >= 1),
    ("weigh-in", "⚖️", "Weigh-In", "Log your weight 3 times", lambda t, s, w: t["weights"] >= 3),
    ("hydrated", "💧", "Hydration Hero", "Log water on 5 different days", lambda t, s, w: t["water_days"] >= 5),
    ("foodie", "🥗", "Mindful Eater", "Log 10 meals", lambda t, s, w: t["meals"] >= 10),
    ("streak-3", "🔥", "On Fire", "3-day streak", lambda t, s, w: s[1] >= 3),
    ("streak-7", "⚡", "Unstoppable", "7-day streak", lambda t, s, w: s[1] >= 7),
    ("streak-30", "👑", "Habit Master", "30-day streak", lambda t, s, w: s[1] >= 30),
    ("hour-power", "⏱️", "Hour Power", "600 total active minutes", lambda t, s, w: t["minutes"] >= 600),
    ("planner", "📋", "Plan Follower", "Complete 5 plan workouts", lambda t, s, w: t["plan_days"] >= 5),
    ("progress", "📉", "Progress Made", "Move 1 kg toward your target", lambda t, s, w: w),
]


def progress_toward_target(user_id, profile):
    tw = profile["target_weight"]
    if not tw:
        return False
    rows = db.query("SELECT weight_kg FROM weight_logs WHERE user_id=? ORDER BY date", (user_id,))
    if len(rows) < 2:
        return False
    first, last = rows[0]["weight_kg"], rows[-1]["weight_kg"]
    return (first - last >= 1 and tw < first) or (last - first >= 1 and tw > first)


def badges(user_id, profile):
    t, s, w = totals(user_id), streaks(user_id), progress_toward_target(user_id, profile)
    return [{"id": b[0], "icon": b[1], "name": b[2], "desc": b[3], "earned": bool(b[4](t, s, w))} for b in BADGES]


def last_n_days(n=7):
    return [(date.today() - timedelta(days=i)).isoformat() for i in range(n - 1, -1, -1)]


def daily_series(user_id, table, column, n=7, agg="SUM"):
    days = last_n_days(n)
    rows = db.query(f"SELECT date, {agg}({column}) v FROM {table} WHERE user_id=? AND date>=? GROUP BY date",
                    (user_id, days[0]))
    m = {r["date"]: r["v"] or 0 for r in rows}
    return days, [m.get(d, 0) for d in days]
