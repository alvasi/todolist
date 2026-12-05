"""Flask app factory — registers blueprints."""

import os

from flask import Flask, send_from_directory
from flask_cors import CORS

from . import auth, tasks, teams
from .db import get_db_connection

# Re-export so existing tests can patch app.api.get_db_connection
# and so blueprints that import from .db still see the patch when we
# also rebind db.get_db_connection in create_app tests via app.db.
__all__ = ["create_app", "get_db_connection"]


def create_app():
    app = Flask(__name__)

    secret = os.environ.get("SECRET_KEY")
    flask_env = os.environ.get("FLASK_ENV", "production")
    if not secret:
        if flask_env == "development":
            secret = "dev-secret-key-change-in-production"
        else:
            raise RuntimeError(
                "SECRET_KEY must be set when FLASK_ENV is not development"
            )
    app.config["SECRET_KEY"] = secret
    app.config["SESSION_COOKIE_SECURE"] = False
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["PERMANENT_SESSION_LIFETIME"] = 86400

    CORS(
        app,
        origins=["http://localhost:5173", "http://0.0.0.0:5173"],
        supports_credentials=True,
        methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        allow_headers=["Content-Type", "Authorization"],
    )

    app.register_blueprint(auth.bp)
    app.register_blueprint(tasks.bp)
    app.register_blueprint(teams.bp)

    @app.route("/")
    def index():
        return send_from_directory("templates", "index.html")

    @app.route("/static/<path:filename>")
    def serve_static(filename):
        return send_from_directory("static", filename)

    return app
