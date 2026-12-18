import json
import secrets
from datetime import date, timedelta
from pathlib import Path

import click
from flask import Flask
from sqlalchemy import delete, select

from .extensions import db
from .tokens import hash_token
from .models import (
    ApiKey,
    Channel,
    GameSystemTypesEnum,
    Team,
    Tournament,
    User,
    UserRoleEnum,
    Video,
    VideoCategoriesEnum,
    VideoStatusEnum,
    WeaponTypesEnum,
)
from .models.base import utcnow
from .schemas import NewUserInput, ValidationFailed, validate
from .users import UNVERIFIED_RETENTION, hash_password, taken_fields

DEFAULT_ACCOUNTS_FILE = Path(__file__).resolve().parent.parent / "seed" / "accounts.example.json"


def _validation_message(exc: ValidationFailed) -> str:
    return "; ".join(f"{e['field']}: {e['message']}" for e in exc.errors)


def create_user(
    username: str, email: str, password: str, language: str, role: UserRoleEnum
) -> User:
    """Legt einen bestätigten Account an. Wirft ValidationFailed bzw. ValueError."""
    data = validate(
        NewUserInput,
        {"username": username, "email": email, "password": password, "language": language},
    )
    for field in taken_fields(username=data.username, email=data.email):  # inkl. gelöschter
        raise ValueError(f"{field} '{getattr(data, field)}' is already taken")

    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password),
        language=data.language,
        role=role,
        email_verified_at=utcnow(),
    )
    db.session.add(user)
    db.session.commit()
    return user


def register_cli(app: Flask) -> None:
    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    @click.option(
        "--language", type=click.Choice(["de", "en"]), default="en", show_default=True,
        help="Sprache für Oberfläche und Mails",
    )
    def create_admin(username: str, email: str, password: str, language: str) -> None:
        """Ersten ADMIN anlegen (direkt bestätigt)."""
        try:
            user = create_user(username, email, password, language, UserRoleEnum.ADMIN)
        except ValidationFailed as exc:
            raise click.ClickException(_validation_message(exc)) from exc
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(f"ADMIN '{user.username}' angelegt.")

    @app.cli.command("delete-unverified-accounts")
    def delete_unverified_accounts() -> None:
        """Accounts, die 5 Tage nach der Registrierung nicht bestätigt sind, endgültig löschen.

        Täglich per Cron (architektur.md).
        """
        click.echo(f"{remove_unverified_accounts()} unbestätigte Accounts gelöscht.")

    @app.cli.command("seed")
    @click.option(
        "--accounts-file",
        type=click.Path(exists=True, dir_okay=False, path_type=Path),
        default=DEFAULT_ACCOUNTS_FILE,
        show_default=True,
        help="JSON-Datei mit den Zugangsdaten der Beispiel-Accounts",
    )
    def seed(accounts_file: Path) -> None:
        """Beispieldaten anlegen (nur lokal und Staging, nie auf Produktion).

        Bereits vorhandene Einträge werden übersprungen; der Befehl kann mehrfach laufen.
        """
        counts = seed_example_data(json.loads(accounts_file.read_text(encoding="utf-8")))
        click.echo(
            "Beispieldaten angelegt: "
            + ", ".join(f"{name}: {count}" for name, count in counts.items())
        )


    @app.cli.command("import-excel")
    @click.argument("path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
    @click.option(
        "--report", "report_file", type=click.Path(dir_okay=False, writable=True, path_type=Path),
        help="Fehlerliste zusätzlich als JSON-Datei schreiben",
    )
    @click.option("--dry-run", is_flag=True, help="Nur prüfen, nichts speichern")
    def import_excel_command(path: Path, report_file: Path | None, dry_run: bool) -> None:
        """Excel-Liste aller Juggervideos einmalig importieren.

        Bereits vorhandene Einträge werden übersprungen; fehlerhafte Zeilen werden aufgelistet.
        """
        from .excel_import import ExcelImportError, import_excel

        try:
            report = import_excel(path, dry_run=dry_run)
        except ExcelImportError as exc:
            raise click.ClickException(str(exc)) from exc

        for entry in report.errors:
            rows = ", ".join(map(str, entry["rows"][:5])) + (" …" if len(entry["rows"]) > 5 else "")
            reasons = "; ".join(
                f"{e.get('column') or e.get('field') or '-'}: {e['message']}" for e in entry["errors"]
            )
            click.echo(f"{entry['sheet']} Zeile {rows} ({entry['entity']} „{entry['label']}“): {reasons}")
        if report_file:
            report_file.write_text(
                json.dumps(report.errors, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
            )
        prefix = "Probelauf, nichts gespeichert. " if dry_run else ""
        click.echo(
            f"{prefix}Angelegt: "
            + ", ".join(f"{k}: {v}" for k, v in report.created.items())
            + " | übersprungen (schon vorhanden): "
            + ", ".join(f"{k}: {v}" for k, v in report.skipped.items())
            + f" | fehlerhafte Einträge: {len(report.errors)}"
        )


def remove_unverified_accounts() -> int:
    result = db.session.execute(
        delete(User).where(
            User.email_verified_at.is_(None),
            User.created_at < utcnow() - UNVERIFIED_RETENTION,
        )
    )
    db.session.commit()
    return result.rowcount


def _get_or_create_deleted(model, lookup: dict, values: dict, counts: dict, key: str):
    """Gelöschter Beispieleintrag (für die Admin-Seite „Gelöschte Einträge“)."""
    query = select(model).where(*(getattr(model, k) == v for k, v in lookup.items()))
    if db.session.scalars(query.where(model.is_deleted.is_(True))).first():
        return
    db.session.add(model(**lookup, **values, is_deleted=True))
    db.session.flush()
    counts[key] += 1


def _get_or_create(model, lookup: dict, values: dict, counts: dict, key: str):
    query = select(model).where(*(getattr(model, k) == v for k, v in lookup.items()))
    if hasattr(model, "is_deleted") and model is not User:
        query = query.where(model.is_deleted.is_(False))
    existing = db.session.scalars(query).first()
    if existing:
        return existing
    obj = model(**lookup, **values)
    db.session.add(obj)
    db.session.flush()
    counts[key] += 1
    return obj


def seed_example_data(accounts: list[dict]) -> dict[str, int]:
    counts = {"users": 0, "api_keys": 0, "teams": 0, "tournaments": 0, "channels": 0, "videos": 0}

    users: dict[str, User] = {}
    for account in accounts:
        role = UserRoleEnum(account["role"])
        existing = db.session.scalars(
            select(User).where(User.username == account["username"])
        ).first()
        if existing:
            users[role.value] = existing
        else:
            users[role.value] = create_user(
                account["username"], account["email"], account["password"],
                account.get("language", "de"), role,
            )
            counts["users"] += 1
        # Beispiel-API-Key mit festem Wert (nur lokal/Staging), z. B. für Import-Tests
        if account.get("api_key"):
            key_hash = hash_token(account["api_key"])
            if not db.session.scalars(select(ApiKey).where(ApiKey.key_hash == key_hash)).first():
                db.session.add(ApiKey(
                    user=users[role.value], name="Beispiel-Key", key_hash=key_hash,
                    auto_approve=bool(account.get("api_key_auto_approve")),
                ))
                counts["api_keys"] += 1

    # Aliase (datenmodell.md) für die Zuordnung durch die YouTube-Importer
    teams = {
        name: _get_or_create(Team, {"name": name}, {"city": city, "aliases": aliases}, counts, "teams")
        for name, city, aliases in [
            ("Rigor Mortis", "Berlin", ["Rigor"]),
            ("Pink Pain", "Hamburg", []),
            ("Leipziger Nachtwache", "Leipzig", ["Nachtwache", "LNW"]),
            ("Falco Jugger", "Köln", ["Falco"]),
            ("Zonenkinder", "Halle", []),
            ("Jugger Mainz", None, []),
        ]
    }

    tournaments = {
        name: _get_or_create(
            Tournament,
            {"name": name, "start_date": start},
            {"city": city, "end_date": start + timedelta(days=days), "jtr_link": link,
             "aliases": aliases},
            counts,
            "tournaments",
        )
        for name, city, start, days, link, aliases in [
            ("Deutsche Meisterschaft", "Berlin", date(2025, 6, 14), 1,
             "https://turniere.jugger.org/tournament.php?id=1", ["DM", "26. Deutsche Meisterschaft"]),
            ("Bembelcup", "Frankfurt", date(2025, 4, 5), 1, None, []),
            ("Leipziger Winterturnier", "Leipzig", date(2026, 1, 17), 0, None, ["Winterturnier"]),
        ]
    }

    channels = {
        name: _get_or_create(Channel, {"channel_link": link}, {"name": name}, counts, "channels")
        for name, link in [
            ("Jugger Videos", "https://www.youtube.com/@jugger-beispiel-videos"),
            ("Jugger Berlin", "https://www.youtube.com/@jugger-beispiel-berlin"),
            ("Jugger Podcast", "https://www.youtube.com/@jugger-beispiel-podcast"),
        ]
    }

    moderator = users.get("moderator")
    user = users.get("user")
    C = VideoCategoriesEnum
    S = VideoStatusEnum
    videos = [
        # (name, Kategorie, Status, Kanal, Uploader, zusätzliche Felder)
        ("DM 2025 Finale: Rigor Mortis vs. Pink Pain", C.MATCH, S.APPROVED, "Jugger Berlin", moderator,
         {"game_system": GameSystemTypesEnum.STONES, "tournament": "Deutsche Meisterschaft",
          "team_one": "Rigor Mortis", "team_two": "Pink Pain", "date_of_recording": date(2025, 6, 15)}),
        ("Bembelcup: Falco Jugger vs. Zonenkinder", C.MATCH, S.PENDING, "Jugger Videos", user,
         {"game_system": GameSystemTypesEnum.SETS, "tournament": "Bembelcup",
          "team_one": "Falco Jugger", "team_two": "Zonenkinder"}),
        ("Winterturnier: Nachtwache vs. Jugger Mainz", C.MATCH, S.DECLINED, "Jugger Videos", None,
         {"game_system": GameSystemTypesEnum.NRW, "tournament": "Leipziger Winterturnier",
          "team_one": "Leipziger Nachtwache", "team_two": "Jugger Mainz"}),
        ("Siegerehrung DM 2025", C.AWARDS, S.APPROVED, "Jugger Berlin", moderator,
         {"tournament": "Deutsche Meisterschaft", "date_of_recording": date(2025, 6, 15)}),
        ("Highlights Bembelcup 2025", C.HIGHLIGHTS, S.APPROVED, "Jugger Videos", moderator,
         {"tournament": "Bembelcup", "date_of_recording": date(2025, 4, 6)}),
        ("Was ist Jugger?", C.REPORTS, S.APPROVED, "Jugger Videos", moderator,
         {"topic": "Jugger für Einsteiger", "comment": "Reportage über den Sport"}),
        ("Pompfen bauen: Langschwert", C.SPARBUILDING, S.APPROVED, "Jugger Videos", moderator,
         {"weapon_type": WeaponTypesEnum.LONGSWORD}),
        ("Kette bauen", C.SPARBUILDING, S.PENDING, "Jugger Videos", user,
         {"weapon_type": WeaponTypesEnum.CHAIN}),
        ("Jugger-Podcast Folge 1", C.PODCAST, S.APPROVED, "Jugger Podcast", moderator,
         {"guests": "Spielerinnen und Spieler aus Berlin"}),
        ("Das Jugger-Lied", C.SONG, S.APPROVED, "Jugger Videos", None, {}),
        ("Lauftraining für Läufer", C.TRAINING, S.APPROVED, "Jugger Berlin", moderator,
         {"date_of_recording": date(2025, 9, 1)}),
        ("Jugger im Schnee", C.OTHER, S.DECLINED, "Jugger Videos", user, {}),
        # nicht auf YouTube: Detailseite zeigt nur den Link
        ("Turnierbericht Leipzig (Vimeo)", C.OTHER, S.APPROVED, "Jugger Videos", moderator,
         {"video_link": "https://vimeo.com/123456789"}),
    ]
    # genug freigegebene Videos für mehrere Seiten auf der Startseite (20 pro Seite)
    videos += [
        (f"Trainingseinheit {n:02d}", C.TRAINING, S.APPROVED, "Jugger Berlin", moderator,
         {"date_of_recording": date(2024, 1, 1) + timedelta(days=14 * n)} if n % 2 else {})
        for n in range(1, 16)
    ]
    # später ergänzte Kategorien am Ende, damit sich die Beispiel-Links der übrigen Videos nicht ändern
    videos += [
        ("Analyse: Rigor Mortis vs. Pink Pain", C.ANALYSIS, S.APPROVED, "Jugger Videos", moderator, {}),
    ]
    now = utcnow()
    for index, (name, category, status, channel, uploader, extra) in enumerate(videos, start=1):
        extra = dict(extra)
        relations = {
            "tournament": tournaments[extra.pop("tournament")] if "tournament" in extra else None,
            "team_one": teams[extra.pop("team_one")] if "team_one" in extra else None,
            "team_two": teams[extra.pop("team_two")] if "team_two" in extra else None,
        }
        reviewed = status is not S.PENDING
        _get_or_create(
            Video,
            {"video_link": extra.pop("video_link", f"https://www.youtube.com/watch?v=beispiel{index:03d}")},
            {
                "name": name,
                "category": category,
                "status": status,
                "upload_date": date(2025, 1, 1) + timedelta(days=20 * index),
                "channel": channels[channel],
                "uploader": uploader,
                "reviewed_by": moderator if reviewed else None,
                "reviewed_at": now if reviewed else None,
                **relations,
                **extra,
            },
            counts,
            "videos",
        )

    # Gelöschte Einträge je Art; das gelöschte Team „Pink Pain“ kollidiert beim Wiederherstellen
    # mit dem aktiven Team gleichen Namens (409)
    _get_or_create_deleted(Team, {"name": "Pink Pain"}, {"city": "Bremen"}, counts, "teams")
    _get_or_create_deleted(Team, {"name": "Aufgelöste Ritter"}, {"city": "Kassel"}, counts, "teams")
    _get_or_create_deleted(
        Tournament, {"name": "Abgesagtes Turnier", "start_date": date(2025, 9, 6)},
        {"city": "Hannover", "end_date": date(2025, 9, 7)}, counts, "tournaments",
    )
    _get_or_create_deleted(
        Channel, {"channel_link": "https://www.youtube.com/@jugger-beispiel-alt"},
        {"name": "Alter Jugger-Kanal"}, counts, "channels",
    )
    _get_or_create_deleted(
        Video, {"video_link": "https://www.youtube.com/watch?v=beispiel-geloescht"},
        {"name": "Doppelt eingereichtes Spiel", "category": C.OTHER, "status": S.APPROVED,
         "upload_date": date(2025, 3, 1), "channel": channels["Jugger Videos"],
         "uploader": user, "reviewed_by": moderator, "reviewed_at": now},
        counts, "videos",
    )
    if not db.session.scalars(select(User).where(User.username == "beispiel-geloescht")).first():
        db.session.add(User(
            username="beispiel-geloescht", email="beispiel-geloescht@example.org",
            password_hash=hash_password(secrets.token_urlsafe(32)), language="de",
            role=UserRoleEnum.USER, email_verified_at=now, is_deleted=True,
        ))
        counts["users"] += 1

    db.session.commit()
    return counts
