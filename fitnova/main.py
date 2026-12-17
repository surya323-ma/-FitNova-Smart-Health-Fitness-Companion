import csv
import io
import json
from datetime import date

from flask import (Blueprint, Response, flash, g, jsonify, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from . import db
from .security import login_required, onboarded_required, to_float, to_int, validate_registration
from .services import calculators as calc
from .services import insights, plans

bp = Blueprint("main", __name__)

MEAL_TYPES = ["Breakfast", "Lunch", "Snack", "Dinner"]


# ---------- helpers ----------
def _date_or_today(value):
    try:
        d = date.fromisoformat(value or "")
        return d.isoformat() if d <= date.today() else insights.today()
    except ValueError:
        return insights.today()


def _latest_weight(uid, profile):
    row = db.query("SELECT weight_kg FROM weight_logs WHERE user_id=? ORDER BY date DESC LIMIT 1", (uid,), one=True)
    return row["weight_kg"] if row else profile["weight_kg"]


def _body_stats(profile, weight):
    b = calc.bmi(weight, profile["height_cm"])
    bmr_v = calc.bmr(weight, profile["height_cm"], profile["age"], profile["gender"])
    tdee_v = calc.tdee(bmr_v, profile["activity_level"])
    cal = calc.calorie_target(tdee_v, profile["goal"])
    return {"bmi": b, "bmi_cat": calc.bmi_category(b), "bmr": bmr_v, "tdee": tdee_v, "target_cal": cal,
            "macros": calc.macro_targets(cal, profile["goal"]),
            "body_fat": calc.body_fat_estimate(b, profile["age"], profile["gender"]),
            "healthy_range": calc.healthy_weight_range(profile["height_cm"])}


def _today_summary(uid, profile, stats):
    t = insights.today()
    q = lambda sql: db.query(sql, (uid, t), one=True)
    eaten = q("SELECT COALESCE(SUM(calories),0) c, COALESCE(SUM(protein),0) p, COALESCE(SUM(carbs),0) cb, "
              "COALESCE(SUM(fats),0) f FROM meal_logs WHERE user_id=? AND date=?")
    water = q("SELECT COALESCE(SUM(ml),0) FROM water_logs WHERE user_id=? AND date=?")[0]
    act = q("SELECT COALESCE(SUM(minutes),0) m, COALESCE(SUM(calories),0) c FROM activity_logs WHERE user_id=? AND date=?")
    return {"eaten": eaten["c"], "protein": round(eaten["p"]), "carbs": round(eaten["cb"]), "fats": round(eaten["f"]),
            "water": water, "water_goal": profile["water_goal_ml"], "minutes": act["m"], "burned": act["c"],
            "target_cal": stats["target_cal"]}


# ---------- public ----------
@bp.route("/")
def landing():
    if g.user:
        return redirect(url_for("main.dashboard"))
    return render_template("landing.html")


# ---------- onboarding / goals ----------
@bp.route("/onboarding", methods=["GET", "POST"])
@login_required
def onboarding():
    if request.method == "POST":
        age = to_int(request.form.get("age"), 12, 100)
        height = to_float(request.form.get("height_cm"), 100, 250)
        weight = to_float(request.form.get("weight_kg"), 25, 300)
        target = to_float(request.form.get("target_weight"), 25, 300) or weight
        gender = request.form.get("gender")
        goal = request.form.get("goal", "stay-fit")
        if None in (age, height, weight) or gender not in ("male", "female") or goal not in plans.GOALS:
            flash("Please fill all fields with valid values.", "error")
            return render_template("onboarding.html", goals=plans.GOALS, levels=calc.ACTIVITY_LEVELS, form=request.form), 400
        level = request.form.get("activity_level", "moderate")
        exp = request.form.get("experience", "beginner")
        pref = request.form.get("diet_pref", "nonveg")
        db.execute("""UPDATE profiles SET age=?, gender=?, height_cm=?, weight_kg=?, target_weight=?, activity_level=?,
                      experience=?, diet_pref=?, goal=?, water_goal_ml=?, completed_onboarding=1 WHERE user_id=?""",
                   (age, gender, height, weight, target, level if level in calc.ACTIVITY_LEVELS else "moderate",
                    exp, pref, goal, calc.water_goal(weight), g.user["id"]))
        db.execute("INSERT OR IGNORE INTO weight_logs(user_id,date,weight_kg) VALUES(?,?,?)",
                   (g.user["id"], insights.today(), weight))
        _save_plan(g.user["id"])
        flash("Profile saved and your personal plan is ready! 🎉", "success")
        return redirect(url_for("main.dashboard"))
    return render_template("onboarding.html", goals=plans.GOALS, levels=calc.ACTIVITY_LEVELS, form=dict(g.profile) if g.profile else {})


@bp.route("/goals", methods=["GET", "POST"])
@onboarded_required
def goals():
    if request.method == "POST":
        goal = request.form.get("goal")
        if goal in plans.GOALS:
            db.execute("UPDATE profiles SET goal=? WHERE user_id=?", (goal, g.user["id"]))
            g.profile = db.query("SELECT * FROM profiles WHERE user_id=?", (g.user["id"],), one=True)
            _save_plan(g.user["id"])
            flash(f"Goal set to {plans.GOALS[goal]['title']}. Your plan was regenerated.", "success")
            return redirect(url_for("main.plan"))
        flash("Pick a valid goal.", "error")
    return render_template("goals.html", goals=plans.GOALS, current=g.profile["goal"])


# ---------- dashboard ----------
@bp.route("/dashboard")
@onboarded_required
def dashboard():
    uid, p = g.user["id"], g.profile
    weight = _latest_weight(uid, p)
    stats = _body_stats(p, weight)
    cur, best = insights.streaks(uid)
    plan_row = db.query("SELECT plan_json FROM plans WHERE user_id=?", (uid,), one=True)
    today_workout = None
    if plan_row:
        day = date.today().strftime("%A")
        sched = json.loads(plan_row["plan_json"])["workout"]["schedule"]
        today_workout = next((d for d in sched if d["day"] == day), None)
    done = bool(db.query("SELECT 1 FROM workout_done WHERE user_id=? AND date=?", (uid, insights.today()), one=True))
    earned = [b for b in insights.badges(uid, p) if b["earned"]]
    return render_template("dashboard.html", weight=weight, stats=stats, today=_today_summary(uid, p, stats),
                           streak=cur, best=best, today_workout=today_workout, workout_done=done,
                           badges=earned[-3:], goal=plans.GOALS[p["goal"]])


# ---------- plan ----------
def _save_plan(uid):
    p = db.query("SELECT * FROM profiles WHERE user_id=?", (uid,), one=True)
    prof = dict(p)
    prof["weight_kg"] = _latest_weight(uid, p)
    data = plans.generate_plan(prof)
    db.execute("""INSERT INTO plans(user_id,goal,plan_json) VALUES(?,?,?)
                  ON CONFLICT(user_id) DO UPDATE SET goal=excluded.goal, plan_json=excluded.plan_json,
                  created_at=CURRENT_TIMESTAMP""", (uid, data["goal"], json.dumps(data)))
    return data


@bp.route("/plan")
@onboarded_required
def plan():
    row = db.query("SELECT plan_json, created_at FROM plans WHERE user_id=?", (g.user["id"],), one=True)
    data = json.loads(row["plan_json"]) if row else _save_plan(g.user["id"])
    done = {r["focus"] for r in db.query("SELECT focus FROM workout_done WHERE user_id=? AND date>=date('now','-6 day')",
                                         (g.user["id"],))}
    return render_template("plan.html", plan=data, today_name=date.today().strftime("%A"), done=done,
                           created=row["created_at"] if row else "")


@bp.route("/plan/regenerate", methods=["POST"])
@onboarded_required
def plan_regenerate():
    _save_plan(g.user["id"])
    flash("Plan regenerated using your latest weight and settings.", "success")
    return redirect(url_for("main.plan"))


@bp.route("/plan/complete", methods=["POST"])
@onboarded_required
def plan_complete():
    focus = request.form.get("focus", "Workout")[:60]
    db.execute("INSERT OR REPLACE INTO workout_done(user_id,date,focus) VALUES(?,?,?)",
               (g.user["id"], insights.today(), focus))
    flash("Workout marked complete. Great job! 💪", "success")
    return redirect(request.referrer or url_for("main.plan"))


# ---------- progress (weight + activity) ----------
@bp.route("/progress")
@onboarded_required
def progress():
    uid, p = g.user["id"], g.profile
    weights = db.query("SELECT * FROM weight_logs WHERE user_id=? ORDER BY date DESC LIMIT 60", (uid,))
    acts = db.query("SELECT * FROM activity_logs WHERE user_id=? ORDER BY date DESC, id DESC LIMIT 30", (uid,))
    cur_w = _latest_weight(uid, p)
    first = db.query("SELECT weight_kg FROM weight_logs WHERE user_id=? ORDER BY date LIMIT 1", (uid,), one=True)
    change = round(cur_w - first["weight_kg"], 1) if first else 0
    eta = calc.weeks_to_goal(cur_w, p["target_weight"], p["goal"])
    return render_template("progress.html", weights=weights, acts=acts, activity_types=list(calc.ACTIVITY_METS),
                           current=cur_w, change=change, target=p["target_weight"], eta=eta, today=insights.today())


@bp.route("/progress/weight", methods=["POST"])
@onboarded_required
def add_weight():
    w = to_float(request.form.get("weight_kg"), 25, 300)
    if w is None:
        flash("Enter a valid weight (25-300 kg).", "error")
    else:
        d = _date_or_today(request.form.get("date"))
        db.execute("""INSERT INTO weight_logs(user_id,date,weight_kg) VALUES(?,?,?)
                      ON CONFLICT(user_id,date) DO UPDATE SET weight_kg=excluded.weight_kg""", (g.user["id"], d, w))
        db.execute("UPDATE profiles SET weight_kg=? WHERE user_id=?", (w, g.user["id"]))
        flash("Weight saved.", "success")
    return redirect(url_for("main.progress"))


@bp.route("/progress/activity", methods=["POST"])
@onboarded_required
def add_activity():
    minutes = to_int(request.form.get("minutes"), 1, 600)
    kind = request.form.get("activity_type")
    if minutes is None or kind not in calc.ACTIVITY_METS:
        flash("Choose an activity and enter minutes (1-600).", "error")
    else:
        kcal = calc.calories_burned(kind, minutes, _latest_weight(g.user["id"], g.profile))
        db.execute("INSERT INTO activity_logs(user_id,date,activity_type,minutes,calories,note) VALUES(?,?,?,?,?,?)",
                   (g.user["id"], _date_or_today(request.form.get("date")), kind, minutes, kcal,
                    request.form.get("note", "")[:120]))
        flash(f"Logged {minutes} min of {kind} (~{kcal} kcal burned).", "success")
    return redirect(url_for("main.progress"))


@bp.route("/progress/<kind>/<int:rid>/delete", methods=["POST"])
@onboarded_required
def delete_log(kind, rid):
    table = {"weight": "weight_logs", "activity": "activity_logs", "meal": "meal_logs", "water": "water_logs"}.get(kind)
    if table:
        db.execute(f"DELETE FROM {table} WHERE id=? AND user_id=?", (rid, g.user["id"]))
        flash("Entry deleted.", "info")
    return redirect(request.referrer or url_for("main.progress"))


# ---------- nutrition ----------
@bp.route("/nutrition")
@onboarded_required
def nutrition():
    uid, p = g.user["id"], g.profile
    stats = _body_stats(p, _latest_weight(uid, p))
    meals = db.query("SELECT * FROM meal_logs WHERE user_id=? AND date=? ORDER BY id", (uid, insights.today()))
    waters = db.query("SELECT * FROM water_logs WHERE user_id=? AND date=? ORDER BY id DESC", (uid, insights.today()))
    return render_template("nutrition.html", today=_today_summary(uid, p, stats), stats=stats, meals=meals,
                           waters=waters, meal_types=MEAL_TYPES)


@bp.route("/nutrition/meal", methods=["POST"])
@onboarded_required
def add_meal():
    name = request.form.get("name", "").strip()[:80]
    cal = to_int(request.form.get("calories"), 0, 5000)
    if not name or cal is None:
        flash("Meal name and calories (0-5000) are required.", "error")
    else:
        mt = request.form.get("meal_type")
        db.execute("INSERT INTO meal_logs(user_id,date,meal_type,name,calories,protein,carbs,fats) VALUES(?,?,?,?,?,?,?,?)",
                   (g.user["id"], insights.today(), mt if mt in MEAL_TYPES else "Snack", name, cal,
                    to_float(request.form.get("protein"), 0, 500) or 0, to_float(request.form.get("carbs"), 0, 800) or 0,
                    to_float(request.form.get("fats"), 0, 400) or 0))
        flash("Meal logged.", "success")
    return redirect(url_for("main.nutrition"))


@bp.route("/nutrition/water", methods=["POST"])
@onboarded_required
def add_water():
    ml = to_int(request.form.get("ml"), 50, 2000)
    if ml is None:
        flash("Enter water amount between 50 and 2000 ml.", "error")
    else:
        db.execute("INSERT INTO water_logs(user_id,date,ml) VALUES(?,?,?)", (g.user["id"], insights.today(), ml))
        flash(f"+{ml} ml water logged 💧", "success")
    return redirect(request.referrer or url_for("main.nutrition"))


# ---------- tools / achievements ----------
@bp.route("/tools", methods=["GET", "POST"])
@onboarded_required
def tools():
    result, form = None, request.form if request.method == "POST" else {}
    if request.method == "POST":
        w, h = to_float(form.get("weight"), 25, 300), to_float(form.get("height"), 100, 250)
        a, gender = to_int(form.get("age"), 12, 100), form.get("gender", "male")
        if None in (w, h, a):
            flash("Enter valid weight, height and age.", "error")
        else:
            b = calc.bmi(w, h)
            bm = calc.bmr(w, h, a, gender)
            td = calc.tdee(bm, form.get("activity_level", "moderate"))
            result = {"bmi": b, "cat": calc.bmi_category(b), "bmr": bm, "tdee": td,
                      "ideal": calc.ideal_weight(h, gender), "range": calc.healthy_weight_range(h),
                      "fat": calc.body_fat_estimate(b, a, gender), "water": calc.water_goal(w),
                      "goals": {k: {"cal": calc.calorie_target(td, k), "macros": calc.macro_targets(calc.calorie_target(td, k), k)}
                                for k in plans.GOALS}}
    return render_template("tools.html", result=result, form=form, levels=calc.ACTIVITY_LEVELS, goals=plans.GOALS,
                           defaults=g.profile)


@bp.route("/achievements")
@onboarded_required
def achievements():
    cur, best = insights.streaks(g.user["id"])
    return render_template("achievements.html", badges=insights.badges(g.user["id"], g.profile), streak=cur, best=best,
                           totals=insights.totals(g.user["id"]))


# ---------- profile ----------
@bp.route("/profile", methods=["GET", "POST"])
@onboarded_required
def profile():
    if request.method == "POST":
        p = g.profile
        age = to_int(request.form.get("age"), 12, 100) or p["age"]
        height = to_float(request.form.get("height_cm"), 100, 250) or p["height_cm"]
        target = to_float(request.form.get("target_weight"), 25, 300) or p["target_weight"]
        water = to_int(request.form.get("water_goal_ml"), 500, 8000) or p["water_goal_ml"]
        level = request.form.get("activity_level", p["activity_level"])
        db.execute("""UPDATE profiles SET age=?, height_cm=?, target_weight=?, water_goal_ml=?, activity_level=?,
                      experience=?, diet_pref=? WHERE user_id=?""",
                   (age, height, target, water, level if level in calc.ACTIVITY_LEVELS else p["activity_level"],
                    request.form.get("experience", p["experience"]), request.form.get("diet_pref", p["diet_pref"]),
                    g.user["id"]))
        _save_plan(g.user["id"])
        flash("Profile updated and plan refreshed.", "success")
        return redirect(url_for("main.profile"))
    return render_template("profile.html", levels=calc.ACTIVITY_LEVELS)


@bp.route("/profile/theme", methods=["POST"])
@login_required
def set_theme():
    theme = "dark" if request.form.get("theme") == "dark" else "light"
    db.execute("UPDATE profiles SET theme=? WHERE user_id=?", (theme, g.user["id"]))
    return jsonify(ok=True, theme=theme)


@bp.route("/profile/password", methods=["POST"])
@login_required
def change_password():
    if not check_password_hash(g.user["password_hash"], request.form.get("current", "")):
        flash("Current password is incorrect.", "error")
    else:
        new = request.form.get("new", "")
        errs = validate_registration("valid_user", "a@b.co", new)
        errs = [e for e in errs if "Password" in e]
        if errs or new != request.form.get("confirm", ""):
            flash(errs[0] if errs else "New passwords do not match.", "error")
        else:
            db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(new), g.user["id"]))
            flash("Password changed.", "success")
    return redirect(url_for("main.profile"))


@bp.route("/profile/delete", methods=["POST"])
@login_required
def delete_account():
    if not check_password_hash(g.user["password_hash"], request.form.get("password", "")):
        flash("Password incorrect. Account not deleted.", "error")
        return redirect(url_for("main.profile"))
    db.execute("DELETE FROM users WHERE id=?", (g.user["id"],))
    session.clear()
    flash("Your account and all data were deleted.", "info")
    return redirect(url_for("main.landing"))


@bp.route("/export.csv")
@login_required
def export_csv():
    uid = g.user["id"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["type", "date", "detail", "value", "extra"])
    for r in db.query("SELECT * FROM weight_logs WHERE user_id=? ORDER BY date", (uid,)):
        w.writerow(["weight", r["date"], "kg", r["weight_kg"], ""])
    for r in db.query("SELECT * FROM activity_logs WHERE user_id=? ORDER BY date", (uid,)):
        w.writerow(["activity", r["date"], r["activity_type"], r["minutes"], f"{r['calories']} kcal"])
    for r in db.query("SELECT * FROM meal_logs WHERE user_id=? ORDER BY date", (uid,)):
        w.writerow(["meal", r["date"], f"{r['meal_type']}: {r['name']}", r["calories"], f"P{r['protein']}/C{r['carbs']}/F{r['fats']}"])
    for r in db.query("SELECT * FROM water_logs WHERE user_id=? ORDER BY date", (uid,)):
        w.writerow(["water", r["date"], "ml", r["ml"], ""])
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=fitnova_export.csv"})


# ---------- JSON API (charts) ----------
@bp.route("/api/dashboard")
@onboarded_required
def api_dashboard():
    uid = g.user["id"]
    days, minutes = insights.daily_series(uid, "activity_logs", "minutes")
    _, burned = insights.daily_series(uid, "activity_logs", "calories")
    _, eaten = insights.daily_series(uid, "meal_logs", "calories")
    _, water = insights.daily_series(uid, "water_logs", "ml")
    return jsonify(days=[d[5:] for d in days], minutes=minutes, burned=burned, eaten=eaten, water=water)


@bp.route("/api/progress")
@onboarded_required
def api_progress():
    uid = g.user["id"]
    rows = db.query("SELECT date, weight_kg FROM weight_logs WHERE user_id=? ORDER BY date DESC LIMIT 60", (uid,))[::-1]
    days, minutes = insights.daily_series(uid, "activity_logs", "minutes", n=14)
    return jsonify(weights={"labels": [r["date"] for r in rows], "values": [r["weight_kg"] for r in rows]},
                   target=g.profile["target_weight"], activity={"labels": [d[5:] for d in days], "values": minutes})


@bp.app_errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, message="This page could not be found."), 404


@bp.app_errorhandler(400)
def bad_request(e):
    return render_template("error.html", code=400, message=getattr(e, "description", "Bad request")), 400
