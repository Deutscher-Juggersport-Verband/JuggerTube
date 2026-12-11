"""Tests laufen gegen eine eigene MySQL-Test-Datenbank (TEST_DB_NAME).

Zu Beginn eines Testlaufs werden alle Tabellen gelöscht und die Migrationen angewendet;
nach jedem Test werden alle Tabellen geleert.
"""

import os

import pytest
from flask_migrate import upgrade
from sqlalchemy import MetaData, text

from app import create_app
from app.config import build_database_uri
from app.extensions import db


def _test_database_uri() -> str:
    name = os.environ.get("TEST_DB_NAME")
    if not name:
        pytest.exit("TEST_DB_NAME ist nicht gesetzt (siehe .env.example).", returncode=2)

    def env(key: str, default: str | None = None) -> str | None:
        return os.environ.get(f"TEST_DB_{key}") or os.environ.get(f"DB_{key}") or default

    return build_database_uri(env("HOST"), env("PORT", "3306"), name, env("USER"), env("PASSWORD"))


@pytest.fixture(scope="session")
def app(tmp_path_factory):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": _test_database_uri(),
        "APP_BASE_URL": "https://juggertube.test",
        "SESSION_COOKIE_SECURE": False,
        "UPLOAD_FOLDER": str(tmp_path_factory.mktemp("uploads")),
        # unabhängig von der Umgebung (ddev setzt PROXY_COUNT=2)
        "RATE_LIMIT_ENABLED": True,
        "PROXY_COUNT": 1,
    })
    with app.app_context():
        reset_database()
        upgrade()
        yield app
        db.session.remove()


def reset_database() -> None:
    """Alle Tabellen der Test-Datenbank löschen (inkl. alembic_version)."""
    meta = MetaData()
    meta.reflect(bind=db.engine)
    with db.engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        meta.drop_all(bind=conn)
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))


@pytest.fixture(autouse=True)
def clean_tables(app):
    app.extensions["outbox"] = []
    app.extensions["rate_limiter"].reset()
    yield
    db.session.rollback()
    with db.engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in db.metadata.sorted_tables:
            conn.execute(table.delete())
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    db.session.remove()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def runner(app):
    return app.test_cli_runner()


@pytest.fixture
def outbox(app):
    return app.extensions["outbox"]
