from flask import Flask, g
from werkzeug.middleware.proxy_fix import ProxyFix

from . import auth, db, gym, main
from .services import gym_tools
from .config import Config
from .security import init_security


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)  # behind Render's proxy
    db.init_app(app)
    init_security(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(gym.bp)
    app.jinja_env.globals.update(guide_id=gym_tools.guide_id_for, quote_of_day=gym_tools.quote_of_day)

    @app.context_processor
    def inject_globals():
        return {"theme": (g.profile["theme"] if g.get("profile") else "light"), "app_name": "FitNova"}

    @app.route("/healthz")
    def healthz():
        return {"status": "ok", "app": "FitNova"}

    @app.template_filter("kg")
    def kg(v):
        return "—" if v is None else f"{v:g}"

    return app
