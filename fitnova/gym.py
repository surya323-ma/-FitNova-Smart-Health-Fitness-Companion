from flask import Blueprint, flash, g, jsonify, redirect, render_template, request, url_for
import json

from . import db
from .security import onboarded_required, to_float, to_int
from .services import gym_tools as gt
from .services.exercise_data import BY_ID, EQUIPMENT, EXERCISES, MUSCLES
from .services.plans import GOALS

bp = Blueprint("gym", __name__, url_prefix="/gym")


def my_equipment():
    rows = db.query("SELECT equipment_id FROM user_equipment WHERE user_id=?", (g.user["id"],))
    return [r["equipment_id"] for r in rows]


@bp.route("/")
@onboarded_required
def hub():
    mine = my_equipment()
    unlocked = [e for e in EXERCISES if gt.can_do(e, mine)]
    return render_template("gym_hub.html", equipment=EQUIPMENT, mine=set(mine), unlocked=len(unlocked), total=len(EXERCISES),
                           sample=unlocked[:6], muscles=MUSCLES)


@bp.route("/equipment", methods=["POST"])
@onboarded_required
def save_equipment():
    chosen = gt.valid_equipment(request.form.getlist("equipment"))
    db.execute("DELETE FROM user_equipment WHERE user_id=?", (g.user["id"],))
    for e in chosen:
        db.execute("INSERT INTO user_equipment(user_id, equipment_id) VALUES(?,?)", (g.user["id"], e))
    n = sum(1 for ex in EXERCISES if gt.can_do(ex, chosen))
    flash(f"Equipment saved. {n} of {len(EXERCISES)} exercises unlocked! 🔓", "success")
    return redirect(url_for("gym.hub"))


@bp.route("/exercises")
@onboarded_required
def exercises():
    mine = my_equipment()
    f = {k: request.args.get(k, "").strip() for k in ("muscle", "level", "q", "equipment")}
    only_mine = request.args.get("mine") == "1"
    items = gt.search(mine, only_mine, f["muscle"] or None, f["level"] or None, f["q"] or None, f["equipment"] or None)
    return render_template("exercises.html", items=items, f=f, only_mine=only_mine, muscles=MUSCLES, equipment=EQUIPMENT,
                           mine=set(mine), can_do=gt.can_do, levels=gt.LEVELS, total=len(EXERCISES))


@bp.route("/exercise/<eid>")
@onboarded_required
def exercise(eid):
    ex = BY_ID.get(eid)
    if not ex:
        return render_template("error.html", code=404, message="Exercise not found."), 404
    mine = my_equipment()
    related = [e for e in EXERCISES if e["muscle"] == ex["muscle"] and e["id"] != eid][:4]
    return render_template("exercise_detail.html", ex=ex, equipment=EQUIPMENT, mine=set(mine) | {"bodyweight"},
                           doable=gt.can_do(ex, mine), related=related, muscle_name=MUSCLES[ex["muscle"]])


@bp.route("/builder", methods=["GET", "POST"])
@onboarded_required
def builder():
    mine = my_equipment()
    uid, p = g.user["id"], g.profile
    routine = None
    if request.method == "POST":
        days = to_int(request.form.get("days"), 2, 6) or 3
        goal = request.form.get("goal") if request.form.get("goal") in GOALS else p["goal"]
        exp = request.form.get("experience") if request.form.get("experience") in gt.LEVELS else p["experience"]
        routine = gt.build_routine(mine, goal, days, exp)
        db.execute("""INSERT INTO gym_routines(user_id, routine_json) VALUES(?,?)
                      ON CONFLICT(user_id) DO UPDATE SET routine_json=excluded.routine_json, created_at=CURRENT_TIMESTAMP""",
                   (uid, json.dumps(routine)))
        flash("Routine generated from your equipment and saved. 💪", "success")
    else:
        row = db.query("SELECT routine_json FROM gym_routines WHERE user_id=?", (uid,), one=True)
        routine = json.loads(row["routine_json"]) if row else None
    return render_template("gym_builder.html", routine=routine, goals=GOALS, levels=gt.LEVELS, mine=mine,
                           equipment=EQUIPMENT, profile=p)


@bp.route("/calculators", methods=["GET", "POST"])
@onboarded_required
def calculators():
    orm = plates = None
    form = request.form if request.method == "POST" else {}
    if request.method == "POST":
        if form.get("tool") == "orm":
            w, r = to_float(form.get("weight"), 1, 600), to_int(form.get("reps"), 1, 30)
            orm = gt.one_rep_max(w, r) if w and r else None
            if not orm:
                flash("Enter weight (1-600 kg) and reps (1-30).", "error")
        else:
            t, bar = to_float(form.get("target"), 1, 700), to_float(form.get("bar"), 5, 30) or 20
            plates = gt.plate_breakdown(t, bar) if t else None
            if not plates:
                flash("Target must be at least the bar weight.", "error")
    return render_template("gym_calc.html", orm=orm, plates=plates, form=form)


@bp.route("/api/exercises")
@onboarded_required
def api_exercises():
    mine = my_equipment()
    sel = [e for e in request.args.get("equipment", "").split(",") if e] or mine
    items = gt.search(sel, only_mine=True, muscle=request.args.get("muscle") or None, level=request.args.get("level") or None,
                      q=request.args.get("q") or None)
    return jsonify(count=len(items), exercises=[{"id": e["id"], "name": e["name"], "muscle": e["muscle"], "level": e["level"],
                                                 "equipment": e["equipment"], "image": url_for("static", filename=e["images"][0])}
                                                for e in items])
