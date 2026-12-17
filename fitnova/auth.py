from flask import Blueprint, flash, redirect, render_template, request, session, url_for, g
from werkzeug.security import check_password_hash, generate_password_hash

from . import db
from .security import safe_next, validate_registration

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        errors = validate_registration(username, email, password)
        if password != request.form.get("confirm", ""):
            errors.append("Passwords do not match.")
        if not errors and db.query("SELECT 1 FROM users WHERE username=? OR email=?", (username, email), one=True):
            errors.append("Username or email already registered.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("register.html", username=username, email=email), 400
        cur = db.execute("INSERT INTO users(username,email,password_hash) VALUES(?,?,?)",
                         (username, email, generate_password_hash(password)))
        db.execute("INSERT INTO profiles(user_id) VALUES(?)", (cur.lastrowid,))
        session.clear()
        session["user_id"] = cur.lastrowid
        flash("Welcome to FitNova! Let's set up your profile.", "success")
        return redirect(url_for("main.onboarding"))
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        ident = request.form.get("identifier", "").strip()
        user = db.query("SELECT * FROM users WHERE username=? OR email=?", (ident, ident.lower()), one=True)
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session.permanent = bool(request.form.get("remember"))
            session["user_id"] = user["id"]
            return redirect(safe_next(request.args.get("next")) or url_for("main.dashboard"))
        flash("Invalid username/email or password.", "error")
        return render_template("login.html", identifier=ident), 401
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.landing"))
