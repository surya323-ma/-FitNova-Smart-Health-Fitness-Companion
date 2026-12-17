"""Auth decorators, CSRF protection and small validators."""
import functools
import re
import secrets

from flask import abort, g, redirect, request, session, url_for, flash

from . import db


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


def init_security(app):
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def _csrf_protect():
        if request.method in ("POST", "PUT", "DELETE", "PATCH"):
            sent = request.form.get("_csrf") or request.headers.get("X-CSRF-Token")
            if not sent or not secrets.compare_digest(sent, session.get("_csrf", "")):
                abort(400, "Invalid or missing CSRF token")

    @app.before_request
    def _load_user():
        uid = session.get("user_id")
        g.user = g.profile = None
        if uid:
            g.user = db.query("SELECT * FROM users WHERE id=?", (uid,), one=True)
            if g.user is None:
                session.clear()
            else:
                g.profile = db.query("SELECT * FROM profiles WHERE user_id=?", (uid,), one=True)

    @app.after_request
    def _headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp


def login_required(view):
    @functools.wraps(view)
    def wrapped(*a, **kw):
        if g.user is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*a, **kw)
    return wrapped


def onboarded_required(view):
    @functools.wraps(view)
    @login_required
    def wrapped(*a, **kw):
        if not g.profile or not g.profile["completed_onboarding"]:
            return redirect(url_for("main.onboarding"))
        return view(*a, **kw)
    return wrapped


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USER_RE = re.compile(r"^[A-Za-z0-9_.-]{3,24}$")


def validate_registration(username, email, password):
    errors = []
    if not USER_RE.match(username or ""):
        errors.append("Username must be 3-24 characters (letters, numbers, _ . -).")
    if not EMAIL_RE.match(email or ""):
        errors.append("Enter a valid email address.")
    if len(password or "") < 8:
        errors.append("Password must be at least 8 characters.")
    elif not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        errors.append("Password must contain letters and numbers.")
    return errors


def safe_next(target):
    return target if target and target.startswith("/") and not target.startswith("//") else None


def to_float(value, lo, hi):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if lo <= v <= hi else None


def to_int(value, lo, hi):
    v = to_float(value, lo, hi)
    return int(v) if v is not None else None
