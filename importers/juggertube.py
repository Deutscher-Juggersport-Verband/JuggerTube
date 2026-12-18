"""Zugriff auf die Juggertube-API: Auswahllisten, vorhandene Links, Massenimport (importer.md)."""

from __future__ import annotations

import time
from typing import Callable

import requests

IMPORT_BATCH_SIZE = 500  # Höchstgrenze von POST /api/import
MAX_RATE_LIMIT_RETRIES = 5
TIMEOUT = 60


class ApiFailure(Exception):
    """Die API ist nicht erreichbar oder antwortet unerwartet (z. B. ungültiger Key) → Abbruch."""


class JuggertubeClient:
    def __init__(self, api_url: str, api_key: str, *, session: requests.Session | None = None,
                 sleep: Callable[[float], None] = time.sleep):
        self.api_url = api_url.rstrip("/")
        self.session = session or requests.Session()
        self.session.headers["Authorization"] = f"Bearer {api_key}"
        self.sleep = sleep

    def _request(self, method: str, path: str, **kwargs) -> dict:
        url = f"{self.api_url}{path}"
        for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
            try:
                response = self.session.request(method, url, timeout=TIMEOUT, **kwargs)
            except requests.RequestException as exc:
                raise ApiFailure(f"{method} {path}: API nicht erreichbar ({exc})") from exc
            # Ratenbegrenzung (60 Requests/Minute pro Key): warten wie angegeben, dann erneut
            if response.status_code == 429 and attempt < MAX_RATE_LIMIT_RETRIES:
                self.sleep(_retry_after(response))
                continue
            if not response.ok:
                raise ApiFailure(f"{method} {path}: HTTP {response.status_code} {_error_text(response)}")
            try:
                return response.json()
            except ValueError as exc:
                raise ApiFailure(f"{method} {path}: Antwort ist kein JSON") from exc
        raise AssertionError("unreachable")

    def teams(self) -> list[dict]:
        return self._request("GET", "/teams/options")["items"]

    def tournaments(self) -> list[dict]:
        return self._request("GET", "/tournaments/options")["items"]

    def video_links(self) -> list[str]:
        return self._request("GET", "/videos/links")["items"]

    def auto_import_channels(self) -> list[str]:
        """YouTube-Kanal-IDs der Kanäle, bei denen in Juggertube „täglich importieren“ an ist."""
        return [c["youtube_channel_id"] for c in self._request("GET", "/channels/auto-import")["items"]
                if c.get("youtube_channel_id")]

    def import_entries(self, kind: str, entries: list[dict]) -> list[dict]:
        """Importiert in Paketen zu höchstens 500 Einträgen; Ergebnisse in Reihenfolge der Einträge."""
        results: list[dict] = []
        for start in range(0, len(entries), IMPORT_BATCH_SIZE):
            batch = entries[start:start + IMPORT_BATCH_SIZE]
            answer = self._request("POST", "/import", json={kind: batch})
            by_index = {item["index"]: item for item in answer.get(kind, [])}
            for index in range(len(batch)):
                results.append(by_index.get(index) or {
                    "index": index, "result": "error",
                    "errors": [{"code": "missing_result", "message": "Kein Ergebnis in der Import-Antwort"}],
                })
        return results


def _retry_after(response: requests.Response) -> float:
    try:
        return max(1.0, float(response.headers.get("Retry-After", "60")))
    except ValueError:
        return 60.0


def _error_text(response: requests.Response) -> str:
    try:
        errors = response.json().get("errors") or []
        return "; ".join(f"{e.get('code')}: {e.get('message')}" for e in errors)
    except (ValueError, AttributeError):
        return response.text[:200]
