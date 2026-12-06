
import os

from flask import Flask, jsonify, redirect, url_for
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .models import db
from .security import (
    initialize_session_security,
    initialize_security_headers,
)
from .i18n import init_i18n


csrf = CSRFProtect()

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    headers_enabled=True
)


def create_app(config_object=None):
    app = Flask(
        __name__,
        instance_relative_config=True
    )

    app.config.from_object(Config)

    if config_object:
        app.config.update(config_object)

    Config.validate()

    secret = app.config.get("SECRET_KEY")

    production = (
        os.getenv("APP_ENV", "").lower() == "production"
        or os.getenv("FLASK_ENV", "").lower() == "production"
        or os.getenv("PRODUCTION", "").lower() == "true"
    )

    if production and (
        not secret or len(secret) < 32
    ):
        raise RuntimeError(
            "Production requires SECRET_KEY with "
            "at least 32 characters."
        )

    if not secret:
        raise RuntimeError(
            "SECRET_KEY is required."
        )

    if production:
        app.config["SESSION_COOKIE_SECURE"] = True

    if not app.config.get(
        "PERMANENT_SESSION_LIFETIME_SECONDS"
    ):
        app.config["PERMANENT_SESSION_LIFETIME_SECONDS"] = 1800

    os.makedirs(
        app.instance_path,
        exist_ok=True
    )

    if app.config.get("TRUST_PROXY"):
        app.wsgi_app = ProxyFix(
            app.wsgi_app,
            x_for=1,
            x_proto=1,
            x_host=1
        )

    db.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    initialize_session_security(app)
    initialize_security_headers(app)
    init_i18n(app)

    from .auth import auth_bp
    from .routes.main import main_bp
    from .routes.plans import plans_bp
    from .routes.admin import admin_bp
    from .routes.lang import lang_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(plans_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(lang_bp)

    # Endpoint-specific request limits.
    limiter.limit(
        "5 per minute"
    )(app.view_functions["auth.login"])

    limiter.limit(
        "3 per hour"
    )(app.view_functions["auth.register"])

    limiter.limit(
        "5 per hour"
    )(app.view_functions["main.onboarding"])

    limiter.limit(
        "10 per minute"
    )(app.view_functions["auth.admin_login"])

    @app.route("/healthz", methods=["GET"])
    @limiter.exempt
    def healthz():
        return jsonify({
            "status": "ok"
        }), 200

    @app.route("/", methods=["GET"])
    def index():
        from flask import session

        if session.get("user_id"):
            return redirect(
                url_for("main.dashboard")
            )

        if session.get("admin_id"):
            return redirect(
                url_for("admin.dashboard")
            )

        return redirect(
            url_for("auth.login")
        )

    @app.errorhandler(429)
    def rate_limit_error(error):
        if app.testing:
            return jsonify({
                "error": (
                    "Too many requests. "
                    "Please try again later."
                )
            }), 429

        from flask import render_template

        return render_template(
            "errors/429.html"
        ), 429

    @app.errorhandler(404)
    def not_found(error):
        from flask import render_template

        return render_template(
            "errors/404.html"
        ), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()

        app.logger.error(
            "Internal error. Request ID: %s",
            __import__("flask").g.get(
                "request_id",
                "unknown"
            )
        )

        from flask import render_template

        return render_template(
            "errors/500.html"
        ), 500

    if app.config.get("AUTO_CREATE_DB", False):
        with app.app_context():
            db.create_all()

            from .auth import seed_admin

            seed_admin()

    return app

    # Apply endpoint-specific rate limits after registering blueprints.
    limited_endpoints = {
        "auth.login": "5 per minute",
        "auth.register": "3 per hour",
        "auth.admin_login": "10 per minute",
        "main.onboarding": "5 per hour",
    }

    for endpoint, limit in limited_endpoints.items():
        app.view_functions[endpoint] = limiter.limit(
            limit
        )(app.view_functions[endpoint])
