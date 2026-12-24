"""Quellen: YouTube Data API v3 (youtube_history) und RSS-Feed (youtube_feed)."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import UTC, date, datetime

import requests

DATA_API = "https://www.googleapis.com/youtube/v3"
FEED_URL = "https://www.youtube.com/feeds/videos.xml"
RETRY_DELAYS = (5, 30, 120)  # Sekunden zwischen den Versuchen bei vorübergehenden Fehlern
_TRANSIENT_STATUS = {500, 502, 503, 504}
_sleep = time.sleep  # in Tests ersetzbar
FEED_SIZE = 15  # so viele Videos enthält der RSS-Feed
_NS = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


class SourceError(Exception):
    """YouTube nicht erreichbar oder unerwartete Antwort → Abbruch des Laufs."""


@dataclass(frozen=True)
class YoutubeVideo:
    video_id: str
    title: str
    channel_id: str
    published: date  # Veröffentlichungsdatum (UTC)


@dataclass(frozen=True)
class YoutubeChannel:
    channel_id: str
    name: str
    uploads_playlist: str


def utc_date(timestamp: str) -> date:
    value = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).date()


def _get(http, url: str, params: dict) -> requests.Response:
    """GET mit erneuten Versuchen bei Netzwerkfehlern und HTTP 5xx (YouTube liefert die gelegentlich)."""
    for attempt in range(len(RETRY_DELAYS) + 1):
        retry = attempt < len(RETRY_DELAYS)
        try:
            response = http.get(url, params=params, timeout=60)
        except requests.RequestException as exc:
            if retry:
                _sleep(RETRY_DELAYS[attempt])
                continue
            reason = str(exc)
            if params.get("key"):  # requests nennt die ganze URL; der Key darf nicht in Log oder Telegram
                reason = reason.replace(params["key"], "***")
            raise SourceError(f"YouTube nicht erreichbar ({reason})") from exc
        if response.status_code in _TRANSIENT_STATUS and retry:
            _sleep(RETRY_DELAYS[attempt])
            continue
        if not response.ok:
            tries = f" nach {attempt + 1} Versuchen" if attempt else ""
            raise SourceError(f"YouTube: HTTP {response.status_code} für {url}{tries}")
        return response
    raise AssertionError("unreachable")


class DataApi:
    def __init__(self, api_key: str, *, session: requests.Session | None = None):
        self.api_key = api_key
        self.http = session or requests.Session()

    def channels(self, channel_ids: list[str]) -> list[YoutubeChannel]:
        found: dict[str, YoutubeChannel] = {}
        for start in range(0, len(channel_ids), 50):
            ids = channel_ids[start:start + 50]
            data = _get(self.http, f"{DATA_API}/channels", {
                "part": "snippet,contentDetails", "id": ",".join(ids), "maxResults": 50, "key": self.api_key,
            }).json()
            for item in data.get("items", []):
                found[item["id"]] = YoutubeChannel(
                    channel_id=item["id"],
                    name=item["snippet"]["title"],
                    uploads_playlist=item["contentDetails"]["relatedPlaylists"]["uploads"],
                )
        missing = [c for c in channel_ids if c not in found]
        if missing:
            raise SourceError("Kanal nicht gefunden: " + ", ".join(missing))
        return [found[c] for c in channel_ids]

    def uploads(self, channel: YoutubeChannel, *, latest: int | None = None) -> list[YoutubeVideo]:
        """Alle Videos der Upload-Playlist (50 pro Seite, alle Seiten); mit latest nur die neuesten (max. 50)."""
        videos: list[YoutubeVideo] = []
        page_token = None
        while True:
            params = {"part": "snippet,contentDetails", "playlistId": channel.uploads_playlist,
                      "maxResults": latest or 50, "key": self.api_key}
            if page_token:
                params["pageToken"] = page_token
            data = _get(self.http, f"{DATA_API}/playlistItems", params).json()
            for item in data.get("items", []):
                details, snippet = item.get("contentDetails", {}), item["snippet"]
                # videoPublishedAt = Veröffentlichung des Videos; publishedAt = Aufnahme in die Playlist
                published = details.get("videoPublishedAt") or snippet["publishedAt"]
                videos.append(YoutubeVideo(
                    video_id=details.get("videoId") or snippet["resourceId"]["videoId"],
                    title=snippet["title"],
                    channel_id=channel.channel_id,
                    published=utc_date(published),
                ))
            page_token = data.get("nextPageToken")
            if latest or not page_token:
                return videos


def feed_videos(channel_id: str, *, session: requests.Session | None = None) -> list[YoutubeVideo]:
    """Die letzten 15 Videos aus dem RSS-Feed des Kanals (kein API-Key nötig)."""
    response = _get(session or requests, FEED_URL, {"channel_id": channel_id})
    try:
        root = ET.fromstring(response.content)
    except ET.ParseError as exc:
        raise SourceError(f"RSS-Feed von {channel_id} ist kein gültiges XML") from exc
    return [
        YoutubeVideo(
            video_id=entry.findtext("yt:videoId", namespaces=_NS),
            title=entry.findtext("atom:title", default="", namespaces=_NS),
            channel_id=entry.findtext("yt:channelId", default=channel_id, namespaces=_NS),
            published=utc_date(entry.findtext("atom:published", namespaces=_NS)),
        )
        for entry in root.findall("atom:entry", _NS)
    ]
