"""Konfiguration ausschließlich über Umgebungsvariablen (siehe .env.example)."""

import os


def _env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name, default)


class Config:
    SECRET_KEY = _env("SECRET_KEY")

    # Datenbank (MySQL)
    DB_HOST = _env("DB_HOST")
    DB_PORT = int(_env("DB_PORT", "3306"))
    DB_NAME = _env("DB_NAME")
    DB_USER = _env("DB_USER")
    DB_PASSWORD = _env("DB_PASSWORD")

    # SMTP
    MAIL_SERVER = _env("MAIL_SERVER")
    MAIL_PORT = int(_env("MAIL_PORT", "587"))
    MAIL_USERNAME = _env("MAIL_USERNAME")
    MAIL_PASSWORD = _env("MAIL_PASSWORD")
    MAIL_USE_TLS = _env("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_DEFAULT_SENDER = _env("MAIL_DEFAULT_SENDER")

    # Profilbilder
    UPLOAD_FOLDER = _env("UPLOAD_FOLDER")
