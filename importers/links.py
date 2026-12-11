"""YouTube-Video-IDs und -Links (importer.md, Bereits vorhandene Videos / Felder)."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit

YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}
_ID = re.compile(r"^[A-Za-z0-9_-]{6,}$")
_PATH_FORMS = ("embed", "shorts", "live", "v")


def youtube_id(link: str) -> str | None:
    """Video-ID aus einem YouTube-Link; None für Links anderer Plattformen."""
    try:
        parts = urlsplit(link.strip())
    except ValueError:
        return None
    host = (parts.hostname or "").lower()
    candidate = None
    if host == "youtu.be":
        candidate = parts.path.strip("/").split("/")[0]
    elif host in YOUTUBE_HOSTS:
        segments = [s for s in parts.path.split("/") if s]
        if segments == ["watch"]:
            candidate = (parse_qs(parts.query).get("v") or [None])[0]
        elif len(segments) >= 2 and segments[0] in _PATH_FORMS:
            candidate = segments[1]
    return candidate if candidate and _ID.match(candidate) else None


def video_link(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def channel_link(channel_id: str) -> str:
    return f"https://www.youtube.com/channel/{channel_id}"
