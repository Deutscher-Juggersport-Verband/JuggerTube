from flask import Blueprint, Flask, jsonify

from .config import Config
from .extensions import db, migrate

api = Blueprint("api", __name__, url_prefix="/api")


@api.get("/health")
def health():
    return jsonify(status="ok")


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    from . import models  # noqa: F401  (Modelle für Migrationen registrieren)
    from .cli import register_cli

    db.init_app(app)
    migrate.init_app(app, db)
    register_cli(app)

    app.register_blueprint(api)
    return app
