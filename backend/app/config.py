"""Konfiguration ausschließlich über Umgebungsvariablen (siehe .env.example)."""

import os
from urllib.parse import quote_plus


def _env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name, default)


def build_database_uri(
    host: str | None, port: int | str, name: str | None, user: str | None, password: str | None
) -> str | None:
    if not (host and name and user):
        return None
    return (
        f"mysql+pymysql://{quote_plus(user)}:{quote_plus(password or '')}"
        f"@{host}:{port}/{name}?charset=utf8mb4"
    )


class Config:
    SECRET_KEY = _env("SECRET_KEY")

    # Datenbank (MySQL)
    DB_HOST = _env("DB_HOST")
    DB_PORT = int(_env("DB_PORT", "3306"))
    DB_NAME = _env("DB_NAME")
    DB_USER = _env("DB_USER")
    DB_PASSWORD = _env("DB_PASSWORD")
    SQLALCHEMY_DATABASE_URI = build_database_uri(DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD)
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # SMTP
    MAIL_SERVER = _env("MAIL_SERVER")
    MAIL_PORT = int(_env("MAIL_PORT", "587"))
    MAIL_USERNAME = _env("MAIL_USERNAME")
    MAIL_PASSWORD = _env("MAIL_PASSWORD")
    MAIL_USE_TLS = _env("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_DEFAULT_SENDER = _env("MAIL_DEFAULT_SENDER")

    # Profilbilder
    UPLOAD_FOLDER = _env("UPLOAD_FOLDER")
