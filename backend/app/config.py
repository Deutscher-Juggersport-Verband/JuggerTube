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


def _bool(value: str | None) -> bool:
    return (value or "").lower() in ("1", "true", "yes")


class Config:
    SECRET_KEY = _env("SECRET_KEY")

    # Öffentliche Adresse der App, für Links in Mails (ohne / am Ende)
    APP_BASE_URL = (_env("APP_BASE_URL") or "").rstrip("/")

    # Session-Cookie (Sessions selbst liegen in der Tabelle sessions)
    SESSION_COOKIE_NAME = "juggertube_session"
    SESSION_COOKIE_SECURE = _bool(_env("SESSION_COOKIE_SECURE", "true"))
    SESSION_LIFETIME_DAYS = 30

    # Uploads: Profilbild max. 2 MB, etwas Puffer für den Multipart-Overhead
    MAX_CONTENT_LENGTH = 3 * 1024 * 1024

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
    MAIL_USE_TLS = _bool(_env("MAIL_USE_TLS", "true"))
    MAIL_DEFAULT_SENDER = _env("MAIL_DEFAULT_SENDER")

    # Profilbilder
    UPLOAD_FOLDER = _env("UPLOAD_FOLDER")

    # Ratenbegrenzung (api.md); nur zum Abschalten in End-to-End-Tests
    RATE_LIMIT_ENABLED = _bool(_env("RATE_LIMIT_ENABLED", "true"))
    # Anzahl vertrauenswürdiger Reverse-Proxys vor dem Backend (für die Client-IP aus X-Forwarded-For)
    PROXY_COUNT = int(_env("PROXY_COUNT", "1"))

    # Serverfehler per Telegram (zweiter Bot, alerts.py); ohne Token und Chat aus
    ALERT_TELEGRAM_BOT_TOKEN = _env("ALERT_TELEGRAM_BOT_TOKEN")
    ALERT_TELEGRAM_CHAT_ID = _env("ALERT_TELEGRAM_CHAT_ID")
    ALERT_MIN_INTERVAL_SECONDS = int(_env("ALERT_MIN_INTERVAL_SECONDS", "600"))
    # Name der Umgebung in den Meldungen (production, staging; lokal: local)
    DEPLOY_ENV = _env("DEPLOY_ENV", "local")
