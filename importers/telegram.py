"""Fehlerliste per Telegram-Bot (importer.md, Fehlerliste und Telegram)."""

from __future__ import annotations

import requests

MAX_LENGTH = 4096
API = "https://api.telegram.org"


def split_message(text: str, limit: int = MAX_LENGTH) -> list[str]:
    """Teilt an Zeilenumbrüchen; einzelne zu lange Zeilen werden hart getrennt."""
    parts: list[str] = []
    current = ""
    for line in text.split("\n"):
        while len(line) > limit:
            if current:
                parts.append(current)
                current = ""
            parts.append(line[:limit])
            line = line[limit:]
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > limit:
            parts.append(current)
            current = line
        else:
            current = candidate
    if current or not parts:
        parts.append(current)
    return parts


def send(token: str, chat_id: str, text: str, *, session: requests.Session | None = None) -> None:
    """Nur-Text (kein parse_mode), damit Titel mit Sonderzeichen unverändert ankommen."""
    http = session or requests
    for part in split_message(text):
        response = http.post(
            f"{API}/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": part, "disable_web_page_preview": True},
            timeout=30,
        )
        response.raise_for_status()
