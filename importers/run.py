"""Gemeinsamer Ablauf beider Skripte: vorhandene Videos überspringen, zuordnen, importieren, melden."""

from __future__ import annotations

import sys
import traceback
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Callable

from . import telegram
from .config import Config, ConfigError, load_config, telegram_from_env
from .juggertube import ApiFailure, JuggertubeClient
from .links import channel_link, video_link, youtube_id
from .categories import categorize
from .matching import Matcher, MatchError
from .titles import tournament_reference
from .youtube import SourceError, YoutubeVideo


@dataclass(frozen=True)
class Failure:
    title: str
    link: str
    reason: str


@dataclass
class Report:
    script: str
    started: datetime = field(default_factory=lambda: datetime.now(UTC))
    created: int = 0
    created_by_category: Counter = field(default_factory=Counter)
    skipped: int = 0
    failures: list[Failure] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def header(self) -> str:
        return f"{self.script} – {self.started:%Y-%m-%d %H:%M} UTC"

    def counts(self) -> str:
        created = str(self.created)
        if self.created_by_category:
            created += " (" + ", ".join(f"{c} {n}" for c, n in sorted(self.created_by_category.items())) + ")"
        return f"Angelegt: {created} | übersprungen: {self.skipped} | fehlerhaft: {len(self.failures)}"


def import_reason(result: dict) -> str:
    """Grund aus der Import-Antwort, z. B. „channel_link: not_found – …“."""
    parts = []
    for error in result.get("errors") or []:
        prefix = f"{error['field']}: " if error.get("field") else ""
        parts.append(f"{prefix}{error.get('code')} – {error.get('message')}")
    return "; ".join(parts) or "Fehler beim Import"


def base_entry(video: YoutubeVideo, category: str) -> dict:
    """Felder jedes importierten Videos (importer.md); übrige Felder bleiben leer."""
    return {
        "name": video.title,
        "category": category,
        "video_link": video_link(video.video_id),
        "upload_date": video.published.isoformat(),
        "channel_link": channel_link(video.channel_id),
    }


def video_entry(video: YoutubeVideo, matcher: Matcher) -> dict:
    """Eintrag für den Import je nach Kategorie; MatchError nur bei Match-Kandidaten."""
    found = categorize(video.title)
    entry = base_entry(video, found.category)
    if found.category == "match":
        match = matcher.match(video.title, video.published)
        entry = {**entry, "game_system": "sets", "team_one": match.team_one, "team_two": match.team_two,
                 "tournament": match.tournament}
    elif found.category == "sparbuilding":
        entry["weapon_type"] = found.weapon_type
    elif found.category in ("highlights", "other"):
        reference = tournament_reference(video.title, highlights=found.category == "highlights")
        if tournament := matcher.optional_tournament(reference, video.published):
            entry["tournament"] = tournament
    return entry


def import_videos(client: JuggertubeClient, videos: list[YoutubeVideo], report: Report) -> None:
    # Vor der Zuordnung: vorhandene Videos (alle Status) still überspringen
    existing = {vid for link in client.video_links() if (vid := youtube_id(link))}
    matcher = Matcher(client.teams(), client.tournaments())

    entries: list[dict] = []
    sources: list[YoutubeVideo] = []
    for video in videos:
        if video.video_id in existing:
            report.skipped += 1
            continue
        existing.add(video.video_id)  # dasselbe Video nur einmal pro Lauf
        try:
            entry = video_entry(video, matcher)
        except MatchError as exc:
            report.failures.append(Failure(video.title, video_link(video.video_id), str(exc)))
            continue
        entries.append(entry)
        sources.append(video)

    if not entries:
        return
    for video, entry, result in zip(sources, entries, client.import_entries("videos", entries)):
        if result["result"] == "created":
            report.created += 1
            report.created_by_category[entry["category"]] += 1
        elif result["result"] == "skipped":  # Duplikat: nicht in der Fehlerliste
            report.skipped += 1
        else:
            report.failures.append(Failure(video.title, video_link(video.video_id), import_reason(result)))


def format_report(report: Report) -> str:
    lines = [report.header(), report.counts(), *report.notes]
    if not report.failures:
        lines.append("Keine Fehler.")
        return "\n".join(lines)
    lines.append("")
    lines.append(f"Nicht importiert ({len(report.failures)}):")
    for failure in report.failures:
        lines += ["", failure.title, failure.link, f"Grund: {failure.reason}"]
    return "\n".join(lines)


def format_abort(report: Report, reason: str) -> str:
    return "\n".join([f"{report.header()}", "ABBRUCH", reason, f"Bis dahin: {report.counts()}"])


def _notify(text: str, telegram_access: tuple[str, str] | None, *, error: bool = False) -> bool:
    print(text, file=sys.stderr if error else sys.stdout)
    if not telegram_access:
        return False
    try:
        telegram.send(*telegram_access, text)
        return True
    except Exception as exc:  # noqa: BLE001 – Versandfehler nur melden
        print(f"Telegram-Versand fehlgeschlagen: {exc}", file=sys.stderr)
        return False


def main(script: str, collect: Callable[[Config, JuggertubeClient, Report], None], *,
         needs_youtube_api_key: bool, env=None) -> int:
    """Exit-Code 0 bei vollständigem Lauf (auch mit Fehlerliste), sonst ungleich 0."""
    report = Report(script)
    try:
        config = load_config(needs_youtube_api_key=needs_youtube_api_key, env=env)
    except ConfigError as exc:
        _notify(format_abort(report, str(exc)), telegram_from_env(env), error=True)
        return 2

    access = (config.telegram_bot_token, config.telegram_chat_id)
    try:
        collect(config, JuggertubeClient(config.api_url, config.api_key), report)
    except (ApiFailure, SourceError) as exc:
        _notify(format_abort(report, str(exc)), access, error=True)
        return 1
    except Exception as exc:  # noqa: BLE001 – jeder Abbruch wird gemeldet
        traceback.print_exc()
        _notify(format_abort(report, f"Unerwarteter Fehler: {type(exc).__name__}: {exc}"), access,
                error=True)
        return 1

    return 0 if _notify(format_report(report), access) else 1
