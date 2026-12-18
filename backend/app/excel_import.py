"""Einmaliger Import der Excel-Liste aller Juggervideos (flask import-excel).

Gelesen werden die Blätter DATA-Channels, DATA-Teams, Output-Tournaments und DATA-Videos.
Reihenfolge: Kanäle, Teams, Turniere, Videos. Was nicht angelegt werden kann, landet mit
Blatt, Zeile und Grund in ExcelImportReport.errors; der Rest wird trotzdem importiert.

- Kanäle: Name und Link aus DATA-Channels. Videos verweisen über den Kanalnamen.
- Teams: Name und Ort aus DATA-Teams. Videos verweisen über den Teamnamen.
- Turniere: Die Tabelle kennt keine Turnierdaten. Ein Turnier entsteht pro (Name, Ort) aus den
  Videozeilen, deren Kategorie ein Turnier erlaubt: start_date/end_date = frühestes/spätestes
  Aufnahmedatum, Ort aus der Videozeile, sonst aus Output-Tournaments, JTR-Link aus der ersten
  Videozeile mit Link. Turniere aus Output-Tournaments ohne Video haben kein Datum -> Fehler.
- Videos: Status APPROVED, kein Uploader. Kategorie, Spielsystem und Pompfenart werden über
  feste Synonyme den Enums zugeordnet; unbekannte Werte sind Fehler. „Result“ hat kein Feld
  im Datenmodell und wird nicht übernommen.
- Mehrfach vorhandene Zeilen (gleicher Name bzw. Link): die erste gilt; weicht eine spätere
  Zeile inhaltlich ab, wird sie als Fehler „duplicate“ gemeldet.
- Einträge, die es in der Datenbank schon gibt (nicht gelöscht), werden übersprungen und
  bleiben Verweisziel. Der Import kann daher gefahrlos erneut laufen.
"""

from __future__ import annotations

import re
import warnings
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from sqlalchemy.exc import IntegrityError

from .api.bulk_import import find_active
from .extensions import db
from .models import (
    Channel,
    GameSystemTypesEnum as System,
    Team,
    Tournament,
    Video,
    VideoCategoriesEnum as Cat,
    VideoStatusEnum,
    WeaponTypesEnum as Weapon,
)
from .models.base import utcnow
from .schemas import ValidationFailed, allowed_fields, apply_video_data, validate, validate_video
from .schemas.entities import ChannelInput, TeamInput, TournamentInput

SHEET_CHANNELS = "DATA-Channels"
SHEET_TEAMS = "DATA-Teams"
SHEET_TOURNAMENTS = "Output-Tournaments"
SHEET_VIDEOS = "DATA-Videos"

# Blatt -> Feld -> Spaltenüberschrift
COLUMNS: dict[str, dict[str, str]] = {
    SHEET_CHANNELS: {"channel_link": "Link", "name": "name"},
    SHEET_TEAMS: {"name": "Teamname", "city": "City/Ort"},
    SHEET_TOURNAMENTS: {"name": "Tournament Name", "city": "City/Ort"},
    SHEET_VIDEOS: {
        "category": "Category",
        "name": "Videoname",
        "video_link": "Link",
        "channel": "Channel",
        "upload_date": "Date of Upload",
        "comment": "Comment",
        "tournament": "Tournament",
        "city": "City",
        "jtr_link": "JTR-Link",
        "date_of_recording": "Date of Recording",
        "team_one": "Team 1",
        "team_two": "Team 2",
        "game_system": "System",
        "weapon_type": "Type of weapon",
        "topic": "Topic",
        "guests": "Guests",
    },
}

# Video-Feld mit ID -> Feld der Tabelle
REFERENCE_FIELDS = {
    "channel_id": "channel",
    "tournament_id": "tournament",
    "team_one_id": "team_one",
    "team_two_id": "team_two",
}

CATEGORIES: dict[str, Cat] = {
    "match // spielvideo": Cat.MATCH,
    "training & tutorial": Cat.TRAINING,
    "other // diverse": Cat.OTHER,
    "reports // berichte": Cat.REPORTS,
    "highlights": Cat.HIGHLIGHTS,
    "analyse": Cat.ANALYSIS,
    "podcast": Cat.PODCAST,
    "how to make spars // pompfenbau": Cat.SPARBUILDING,
    "musik": Cat.SONG,
    "musikvideo": Cat.SONG,
    "song": Cat.SONG,
    "siegerehrung": Cat.AWARDS,
    **{c.value: c for c in Cat},
}

GAME_SYSTEMS: dict[str, System] = {
    "steine": System.STONES,
    "satzsystem": System.SETS,
    "satzsystem (bis 10 punkte)": System.SETS,
    "satzsystem (bis 10 punkte": System.SETS,
    "nrw-system": System.NRW,
    **{s.value: s for s in System},
}

WEAPON_TYPES: dict[str, Weapon] = {
    "kette": Weapon.CHAIN,
    "chain": Weapon.CHAIN,
    "q-tip": Weapon.QTIP,
    "qtip": Weapon.QTIP,
    "langpompfe": Weapon.LONGSWORD,
    "mandoble / long sword / longpompfe": Weapon.LONGSWORD,
    "long sword": Weapon.LONGSWORD,
    "longsword": Weapon.LONGSWORD,
    "stab": Weapon.STAFF,
    "stab / baston": Weapon.STAFF,
    "staff": Weapon.STAFF,
    "schild": Weapon.SHIELD,
    "schildbau": Weapon.SHIELD,
    "shield": Weapon.SHIELD,
    "escudo / shield": Weapon.SHIELD,
    "qwik": Weapon.QWIK,
}

# Platzhalter in der Tabelle, die „kein Wert“ bedeuten
PLACEHOLDERS = {"/", "-", "nicht gelistet"}
EXCEL_ERRORS = {"#REF!", "#N/A", "#VALUE!", "#DIV/0!", "#NAME?", "#NUM!", "#NULL!"}

GERMAN_DATE = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$")


class ExcelImportError(Exception):
    """Datei oder Aufbau der Tabelle passt nicht (fehlendes Blatt oder Spalte)."""


@dataclass
class ExcelImportReport:
    created: dict[str, int] = field(
        default_factory=lambda: {"channels": 0, "teams": 0, "tournaments": 0, "videos": 0})
    skipped: dict[str, int] = field(
        default_factory=lambda: {"channels": 0, "teams": 0, "tournaments": 0, "videos": 0})
    # {"sheet", "rows", "entity", "label", "errors": [{"field", "column", "code", "message"}]}
    errors: list[dict[str, Any]] = field(default_factory=list)

    def add_error(self, sheet: str, rows: list[int], entity: str, label: str | None,
                  errors: list[dict]) -> None:
        columns = COLUMNS.get(sheet, {})
        if entity == "tournament" and sheet == SHEET_VIDEOS:
            columns = {**columns, "name": "Tournament"}
        self.errors.append({
            "sheet": sheet,
            "rows": rows,
            "entity": entity,
            "label": label,
            "errors": [{**e, "column": columns.get(e.get("field"))} for e in errors],
        })


def _present(data: dict[str, Any]) -> dict[str, Any]:
    """Ohne None-Werte, damit fehlende Pflichtfelder als „missing“ gemeldet werden."""
    return {k: v for k, v in data.items() if v is not None}


def _err(field: str | None, code: str, message: str) -> dict:
    return {"field": field, "code": code, "message": message}


# --- Werte aus der Tabelle ------------------------------------------------------------------

def clean(value: Any) -> Any:
    """Text trimmen; leere Zellen, Excel-Fehler (#REF! …) und Platzhalter -> None."""
    if isinstance(value, str):
        value = value.strip()
        if value == "" or value in EXCEL_ERRORS or value.lower() in PLACEHOLDERS:
            return None
    return value


def parse_date(value: Any) -> date | None:
    """Datum aus der Zelle; Text im Format TT.MM.JJJJ wird umgewandelt. ValueError bei Unsinn."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    match = GERMAN_DATE.match(str(value))
    if match:
        day, month, year = map(int, match.groups())
        return date(year, month, day)
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ValueError(f"'{value}' is not a valid date") from None


def normalize_link(value: str | None) -> str | None:
    if value and not re.match(r"^[a-z]+://", value, re.IGNORECASE):
        return f"https://{value}"  # z. B. „youtube.com/watch?v=…“
    return value


def video_name(name: str | None, link: str | None) -> str | None:
    """In der Tabelle steht der Link oft hinten am Videonamen; dann abschneiden."""
    if name and link and name.endswith(link) and name != link:
        return name[: -len(link)].strip()
    return name


def lookup(mapping: dict[str, Any], value: Any) -> Any:
    return mapping.get(str(value).strip().lower()) if value is not None else None


def read_sheet(workbook, sheet: str) -> list[tuple[int, dict[str, Any]]]:
    """Zeilen als (Excel-Zeilennummer, {Feld: bereinigter Wert}); leere Zeilen fallen weg."""
    if sheet not in workbook.sheetnames:
        raise ExcelImportError(f"Sheet '{sheet}' not found")
    rows = workbook[sheet].iter_rows(values_only=True)
    header = [str(h).strip() if h is not None else None for h in next(rows, ())]
    indexes = {}
    for name, column in COLUMNS[sheet].items():
        if column not in header:
            raise ExcelImportError(f"Column '{column}' not found in sheet '{sheet}'")
        indexes[name] = header.index(column)
    result = []
    for number, row in enumerate(rows, start=2):
        values = {name: clean(row[i]) if i < len(row) else None for name, i in indexes.items()}
        if any(v is not None for v in values.values()):
            result.append((number, values))
    return result


# --- Anlegen ----------------------------------------------------------------------------------

def _create(build) -> tuple[Any | None, list[dict]]:
    """In einem Savepoint anlegen, damit ein Fehler den Rest nicht abbricht."""
    try:
        with db.session.begin_nested():
            obj = build()
            db.session.add(obj)
            db.session.flush()
    except IntegrityError:
        return None, [_err(None, "taken", "Entry already exists")]
    return obj, []


def _dedupe(rows, key: str, sheet: str, entity: str, report: ExcelImportReport):
    """Erste Zeile je Schlüssel; abweichende spätere Zeilen als duplicate melden."""
    first: dict[str, tuple[int, dict]] = {}
    for number, values in rows:
        k = values.get(key)
        if k is None:
            first.setdefault(f"__row{number}", (number, values))  # Validierung meldet missing
            continue
        if k in first:
            seen_number, seen = first[k]
            if seen != values:
                report.add_error(sheet, [number], entity, str(k), [_err(
                    key, "duplicate", f"Same {key} as row {seen_number} with different data; ignored")])
            continue
        first[k] = (number, values)
    return list(first.values())


def _import_simple(rows, sheet, entity, kind, schema, model, key_fields, report) -> dict[str, Any]:
    """Kanäle bzw. Teams anlegen; Ergebnis: Merkmal (Name) -> Eintrag."""
    by_name: dict[str, Any] = {}
    for number, values in rows:
        label = values.get("name")
        try:
            data = validate(schema, _present(values))
        except ValidationFailed as exc:
            report.add_error(sheet, [number], entity, label, exc.errors)
            continue
        existing = find_active(model, **{f: getattr(data, f) for f in key_fields})
        if existing is not None:
            obj, errors = existing, []
            report.skipped[kind] += 1
            if key_fields == ("name",) and existing.name != data.name:
                # MySQL vergleicht ohne Groß-/Kleinschreibung und Akzente (Legion = Legión)
                report.add_error(sheet, [number], entity, label, [_err(
                    "name", "duplicate",
                    f"Same as existing '{existing.name}' apart from case/accents; "
                    "videos are linked to it")])
        else:
            obj, errors = _create(lambda: model(**data.model_dump()))
            if obj is not None:
                report.created[kind] += 1
        if errors:
            report.add_error(sheet, [number], entity, label, errors)
        elif data.name not in by_name:
            by_name[data.name] = obj
    return by_name


@dataclass
class _TournamentGroup:
    name: str
    city: str | None
    rows: list[int] = field(default_factory=list)
    dates: list[date] = field(default_factory=list)
    jtr_link: str | None = None


def _tournament_key(values: dict, sheet_cities: dict[str, str | None]) -> tuple[str, str | None]:
    name = values["tournament"]
    return name, values.get("city") or sheet_cities.get(name)


def _sheet_cities(tournament_rows) -> dict[str, str]:
    """Ort je Turniername aus Output-Tournaments, nur wenn er eindeutig ist."""
    cities: dict[str, set[str]] = defaultdict(set)
    for _, values in tournament_rows:
        if values.get("name") and values.get("city"):
            cities[values["name"]].add(values["city"])
    return {name: next(iter(c)) for name, c in cities.items() if len(c) == 1}


def _import_tournaments(video_rows, tournament_rows, sheet_cities, report) -> dict[tuple, Tournament | None]:
    """Turniere aus den Videozeilen ableiten; Ergebnis: (Name, Ort) -> Turnier oder None."""
    groups: dict[tuple, _TournamentGroup] = {}
    for number, values in video_rows:
        category = lookup(CATEGORIES, values.get("category"))
        if not values.get("tournament") or category is None \
                or "tournament_id" not in allowed_fields(category):
            continue
        key = _tournament_key(values, sheet_cities)
        group = groups.setdefault(key, _TournamentGroup(*key))
        group.rows.append(number)
        try:
            if (recorded := parse_date(values.get("date_of_recording"))) is not None:
                group.dates.append(recorded)
        except ValueError:
            pass  # wird beim Video gemeldet
        if group.jtr_link is None and values.get("jtr_link"):
            group.jtr_link = normalize_link(values["jtr_link"])

    result: dict[tuple, Tournament | None] = {}
    for key, group in groups.items():
        data_in = {
            "name": group.name,
            "city": group.city,
            "start_date": min(group.dates) if group.dates else None,
            "end_date": max(group.dates) if group.dates else None,
            "jtr_link": group.jtr_link,
        }
        result[key] = None
        try:
            data = validate(TournamentInput, _present(data_in))
        except ValidationFailed as exc:
            errors = [_tournament_error(e) for e in exc.errors]
            report.add_error(SHEET_VIDEOS, group.rows, "tournament", group.name, errors)
            continue
        existing = find_active(Tournament, name=data.name, start_date=data.start_date)
        if existing is not None:
            result[key] = existing
            report.skipped["tournaments"] += 1
            continue
        obj, errors = _create(lambda: Tournament(**data.model_dump()))
        if errors:
            report.add_error(SHEET_VIDEOS, group.rows, "tournament", group.name, errors)
        else:
            result[key] = obj
            report.created["tournaments"] += 1

    # Turniere ohne Video: ohne Aufnahmedatum gibt es kein start_date/end_date
    used = {name for name, _ in groups}
    for number, values in tournament_rows:
        name = values.get("name")
        if name and name not in used:
            used.add(name)
            report.add_error(SHEET_TOURNAMENTS, [number], "tournament", name, [
                _err(f, "missing", "No video with a date of recording for this tournament")
                for f in ("start_date", "end_date")
            ])
    return result


def _tournament_error(error: dict) -> dict:
    if error.get("field") in ("start_date", "end_date") and error.get("code") == "missing":
        return {**error, "field": "date_of_recording",
                "message": f"{error['field']} is derived from Date of Recording; no video has one"}
    if error.get("field") == "city" and error.get("code") == "missing":
        return {**error, "message": "No City in the video rows and none in Output-Tournaments"}
    return error


def _video_payload(values: dict, category: Cat | None, refs: dict, report_errors: list[dict]):
    """Werte einer Videozeile in Eingabedaten für validate_video übersetzen."""
    link = normalize_link(values.get("video_link"))
    payload: dict[str, Any] = {
        "name": video_name(values.get("name"), link),
        "category": category,
        "video_link": link,
        "comment": values.get("comment"),
        "topic": values.get("topic"),
        "guests": values.get("guests"),
    }
    for date_field in ("upload_date", "date_of_recording"):
        try:
            payload[date_field] = parse_date(values.get(date_field))
        except ValueError as exc:
            report_errors.append(_err(date_field, "invalid_date", str(exc)))

    allowed = allowed_fields(category) if category else set()
    for name, mapping, enum_name in (("game_system", GAME_SYSTEMS, "System"),
                                     ("weapon_type", WEAPON_TYPES, "Type of weapon")):
        raw = values.get(name)
        if name not in allowed or raw is None:
            continue
        payload[name] = lookup(mapping, raw)
        if payload[name] is None:
            report_errors.append(_err(name, "invalid_value", f"Unknown {enum_name} '{raw}'"))

    channel = refs["channels"].get(values.get("channel")) if values.get("channel") else None
    payload["channel_id"] = channel.id if channel else None
    if values.get("channel") and channel is None:
        report_errors.append(_err("channel", "not_found",
                                  f"Channel '{values['channel']}' does not exist"))

    for id_field, name in (("team_one_id", "team_one"), ("team_two_id", "team_two")):
        team_name = values.get(name)
        if id_field not in allowed or team_name is None:
            continue
        team = refs["teams"].get(team_name)
        payload[id_field] = team.id if team else None
        if team is None:
            report_errors.append(_err(name, "not_found", f"Team '{team_name}' does not exist"))

    if "tournament_id" in allowed and values.get("tournament"):
        key = _tournament_key(values, refs["sheet_cities"])
        tournament = refs["tournaments"].get(key)
        payload["tournament_id"] = tournament.id if tournament else None
        if tournament is None:
            report_errors.append(_err("tournament", "invalid_reference",
                                      f"Tournament '{key[0]}' could not be created (see its error)"))
    return payload


def _import_videos(rows, refs, report) -> None:
    now = utcnow()
    for number, values in _dedupe(rows, "video_link", SHEET_VIDEOS, "video", report):
        label = values.get("name")
        errors: list[dict] = []
        category = lookup(CATEGORIES, values.get("category"))
        if values.get("category") is not None and category is None:
            errors.append(_err("category", "invalid_value",
                               f"Unknown Category '{values['category']}'"))
        payload = _video_payload(values, category, refs, errors)
        try:
            data = validate_video(_present(payload))
        except ValidationFailed as exc:
            reported = {e["field"] for e in errors}
            for e in exc.errors:
                f = REFERENCE_FIELDS.get(e.get("field"), e.get("field"))
                if f not in reported:  # bereits mit genauerem Grund gemeldet
                    errors.append({**e, "field": f})
            data = None
        if errors:
            report.add_error(SHEET_VIDEOS, [number], "video", label, errors)
            continue

        if find_active(Video, video_link=data.video_link) is not None:
            report.skipped["videos"] += 1
            continue

        def build() -> Video:
            video = apply_video_data(Video(), data)
            video.status = VideoStatusEnum.APPROVED
            video.reviewed_at = now
            return video

        obj, create_errors = _create(build)
        if create_errors:
            report.add_error(SHEET_VIDEOS, [number], "video", label, create_errors)
        else:
            report.created["videos"] += 1


def import_excel(path: str | Path, *, dry_run: bool = False) -> ExcelImportReport:
    """Excel-Liste importieren; fehlerhafte Einträge stehen in report.errors.

    dry_run: alles prüfen und anlegen, am Ende aber zurückrollen.
    """
    with warnings.catch_warnings():
        # openpyxl warnt bei Datenvalidierungen in der Tabelle; für den Import egal
        warnings.simplefilter("ignore", UserWarning)
        try:
            workbook = load_workbook(path, read_only=True, data_only=True)
        except (OSError, ValueError, KeyError) as exc:
            raise ExcelImportError(f"Cannot read '{path}': {exc}") from exc
        try:
            sheets = {s: read_sheet(workbook, s) for s in COLUMNS}
        finally:
            workbook.close()

    report = ExcelImportReport()
    try:
        channels = _import_simple(
            _dedupe(sheets[SHEET_CHANNELS], "name", SHEET_CHANNELS, "channel", report),
            SHEET_CHANNELS, "channel", "channels", ChannelInput, Channel, ("channel_link",), report)
        teams = _import_simple(
            _dedupe(sheets[SHEET_TEAMS], "name", SHEET_TEAMS, "team", report),
            SHEET_TEAMS, "team", "teams", TeamInput, Team, ("name",), report)
        sheet_cities = _sheet_cities(sheets[SHEET_TOURNAMENTS])
        tournaments = _import_tournaments(
            sheets[SHEET_VIDEOS], sheets[SHEET_TOURNAMENTS], sheet_cities, report)
        refs = {"channels": channels, "teams": teams, "tournaments": tournaments,
                "sheet_cities": sheet_cities}
        _import_videos(sheets[SHEET_VIDEOS], refs, report)
    except Exception:
        db.session.rollback()
        raise
    if dry_run:
        db.session.rollback()
    else:
        db.session.commit()
    return report
