from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .extensions import db, migrate


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    from . import models  # noqa: F401  (Modelle für Migrationen registrieren)
    from .alerts import register_alerts
    from .api import api
    from .auth import load_current_user
    from .cli import register_cli
    from .errors import register_error_handlers
    from .openapi import register_openapi
    from .ratelimit import SlidingWindowLimiter, check_rate_limit

    db.init_app(app)
    migrate.init_app(app, db)
    register_cli(app)
    register_error_handlers(app)
    register_alerts(app)

    if app.config["PROXY_COUNT"]:
        count = app.config["PROXY_COUNT"]
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=count, x_proto=count)

    app.extensions["rate_limiter"] = SlidingWindowLimiter()
    app.before_request(load_current_user)
    app.before_request(check_rate_limit)
    app.register_blueprint(api)
    register_openapi(app)
    return app
