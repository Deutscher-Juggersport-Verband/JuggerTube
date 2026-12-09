from flask import Flask

from .config import Config
from .extensions import db, migrate


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    from . import models  # noqa: F401  (Modelle für Migrationen registrieren)
    from .api import api
    from .auth import load_current_user
    from .cli import register_cli
    from .errors import register_error_handlers

    db.init_app(app)
    migrate.init_app(app, db)
    register_cli(app)
    register_error_handlers(app)

    app.before_request(load_current_user)
    app.register_blueprint(api)
    return app
