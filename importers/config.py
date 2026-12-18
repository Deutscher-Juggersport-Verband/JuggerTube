"""Konfiguration ausschließlich über Umgebungsvariablen (importer.md, Konfiguration)."""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    api_url: str
    api_key: str
    telegram_bot_token: str
    telegram_chat_id: str
    youtube_api_key: str | None = None


def telegram_from_env(env=None) -> tuple[str, str] | None:
    """Telegram-Zugang, sofern vollständig gesetzt; auch für Meldungen bei fehlerhafter Konfiguration."""
    env = os.environ if env is None else env
    token, chat = env.get("TELEGRAM_BOT_TOKEN", "").strip(), env.get("TELEGRAM_CHAT_ID", "").strip()
    return (token, chat) if token and chat else None


def load_config(*, needs_youtube_api_key: bool, env=None) -> Config:
    env = os.environ if env is None else env
    required = ["JT_API_URL", "JT_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"]
    if needs_youtube_api_key:
        required.append("YOUTUBE_API_KEY")
    missing = [name for name in required if not env.get(name, "").strip()]
    if missing:
        raise ConfigError("Fehlende Umgebungsvariablen: " + ", ".join(missing))

    return Config(
        api_url=env["JT_API_URL"].strip().rstrip("/"),
        api_key=env["JT_API_KEY"].strip(),
        telegram_bot_token=env["TELEGRAM_BOT_TOKEN"].strip(),
        telegram_chat_id=env["TELEGRAM_CHAT_ID"].strip(),
        youtube_api_key=env.get("YOUTUBE_API_KEY", "").strip() or None,
    )
