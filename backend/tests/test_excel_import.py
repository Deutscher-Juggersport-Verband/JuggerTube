from datetime import date, datetime

import pytest
from openpyxl import Workbook
from sqlalchemy import select

from app.excel_import import (
    COLUMNS,
    SHEET_CHANNELS,
    SHEET_TEAMS,
    SHEET_TOURNAMENTS,
    SHEET_VIDEOS,
    ExcelImportError,
    import_excel,
)
from app.extensions import db
from app.models import (
    Channel,
    GameSystemTypesEnum,
    Team,
    Tournament,
    Video,
    VideoCategoriesEnum,
    VideoStatusEnum,
    WeaponTypesEnum,
)

from .factories import make_team

CHANNELS = [{"Link": "https://www.youtube.com/channel/abc", "name": "ae²ae³"}]
TEAMS = [{"Teamname": "Pink Pain", "City/Ort": "Mainz"},
         {"Teamname": "Gossenhauer", "City/Ort": "Erlangen"}]
TOURNAMENTS = [{"Tournament Name": "Frängsche", "City/Ort": "Erlangen"}]


def video(**kw):
    row = {
        "Category": "Match // Spielvideo",
        "Videoname": "Pink Pain - Gossenhauer https://youtu.be/one",
        "Link": "https://youtu.be/one",
        "Channel": "ae²ae³",
        "Date of Upload": datetime(2019, 10, 6),
        "Tournament": "Frängsche",
        "City": "Erlangen",
        "JTR-Link": "https://turniere.jugger.org/tournament.php?id=1",
        "Date of Recording": datetime(2019, 8, 10),
        "Team 1": "Pink Pain",
        "Team 2": "Gossenhauer",
        "System": "Steine",
        "Result": "6:5",
    }
    row.update(kw)
    return row


def write_workbook(path, channels=CHANNELS, teams=TEAMS, tournaments=TOURNAMENTS, videos=()):
    wb = Workbook()
    wb.remove(wb.active)
    for sheet, rows in ((SHEET_VIDEOS, videos), (SHEET_TEAMS, teams),
                        (SHEET_CHANNELS, channels), (SHEET_TOURNAMENTS, tournaments)):
        ws = wb.create_sheet(sheet)
        header = list(COLUMNS[sheet].values()) + (["Result"] if sheet == SHEET_VIDEOS else [])
        ws.append(header)
        for row in rows:
            ws.append([row.get(column) for column in header])
    wb.save(path)
    return path


@pytest.fixture
def xlsx(tmp_path):
    return lambda **kw: write_workbook(tmp_path / "liste.xlsx", **kw)


def errors_for(report, entity):
    return [e for e in report.errors if e["entity"] == entity]


def test_imports_valid_rows(xlsx):
    path = xlsx(videos=[
        video(),
        video(Link="youtube.com/watch?v=two", Videoname="Zweites Spiel",
              **{"Date of Recording": datetime(2019, 8, 11), "Team 1": "Gossenhauer",
                 "Team 2": "Pink Pain", "System": "Satzsystem (bis 10 Punkte)"}),
        video(Category="How to make spars // Pompfenbau", Link="https://youtu.be/kette",
              Videoname="Kette bauen", **{"Type of weapon": "Kette", "Date of Upload": "20.09.2016"}),
    ])

    report = import_excel(path)

    assert report.errors == []
    assert report.created == {"channels": 1, "teams": 2, "tournaments": 1, "videos": 3}
    tournament = db.session.scalars(select(Tournament)).one()
    assert (tournament.name, tournament.city) == ("Frängsche", "Erlangen")
    assert (tournament.start_date, tournament.end_date) == (date(2019, 8, 10), date(2019, 8, 11))
    assert tournament.jtr_link == "https://turniere.jugger.org/tournament.php?id=1"

    first = db.session.scalars(select(Video).where(Video.video_link == "https://youtu.be/one")).one()
    assert first.name == "Pink Pain - Gossenhauer"  # angehängter Link entfernt
    assert first.status is VideoStatusEnum.APPROVED and first.uploader is None
    assert first.game_system is GameSystemTypesEnum.STONES
    assert (first.team_one.name, first.team_two.name) == ("Pink Pain", "Gossenhauer")
    assert first.channel.name == "ae²ae³"

    second = db.session.scalars(
        select(Video).where(Video.video_link == "https://youtube.com/watch?v=two")).one()
    assert second.game_system is GameSystemTypesEnum.SETS

    spar = db.session.scalars(select(Video).where(Video.video_link == "https://youtu.be/kette")).one()
    assert spar.category is VideoCategoriesEnum.SPARBUILDING
    assert spar.weapon_type is WeaponTypesEnum.CHAIN
    assert spar.upload_date == date(2016, 9, 20)
    assert spar.tournament is None and spar.team_one is None  # für die Kategorie nicht erlaubt


def test_second_run_skips_everything(xlsx):
    path = xlsx(videos=[video()])
    import_excel(path)

    report = import_excel(path)

    assert report.created == {"channels": 0, "teams": 0, "tournaments": 0, "videos": 0}
    assert report.skipped == {"channels": 1, "teams": 2, "tournaments": 1, "videos": 1}
    assert db.session.scalars(select(Video)).all().__len__() == 1


def test_reports_missing_fields_and_imports_the_rest(xlsx):
    path = xlsx(videos=[
        video(),
        video(Link="https://youtu.be/no-system", System=None),
        video(Category="Reports // Berichte", Link="https://youtu.be/report"),  # topic fehlt
    ])

    report = import_excel(path)

    assert report.created["videos"] == 1
    by_row = {e["rows"][0]: e for e in errors_for(report, "video")}
    assert set(by_row) == {3, 4}
    assert by_row[3]["sheet"] == SHEET_VIDEOS
    assert [(e["field"], e["column"], e["code"]) for e in by_row[3]["errors"]] == [
        ("game_system", "System", "missing")]
    assert [(e["field"], e["code"]) for e in by_row[4]["errors"]] == [("topic", "missing")]


def test_reports_unknown_references_and_values(xlsx):
    path = xlsx(videos=[
        video(Channel="Julinho9"),
        video(Link="https://youtu.be/b", **{"Team 2": "Prism"}),
        video(Link="https://youtu.be/c", Category="Single Competition"),
        video(Link="https://youtu.be/d", System="Würfeln"),
        video(Link="https://youtu.be/e", Category="How to make spars // Pompfenbau",
              **{"Type of weapon": "Stab, Kette"}),
    ])

    report = import_excel(path)

    found = {(e["rows"][0], err["field"], err["code"])
             for e in errors_for(report, "video") for err in e["errors"]}
    assert found == {
        (2, "channel", "not_found"),
        (3, "team_two", "not_found"),
        (4, "category", "invalid_value"),
        (5, "game_system", "invalid_value"),
        (6, "weapon_type", "invalid_value"),
    }
    assert report.created["videos"] == 0


def test_tournament_without_recording_date_fails_with_its_videos(xlsx):
    path = xlsx(
        tournaments=[{"Tournament Name": "Ohne Datum", "City/Ort": "Wien"},
                     {"Tournament Name": "Ohne Video", "City/Ort": "Kiel"}],
        videos=[video(Tournament="Ohne Datum", City=None, **{"Date of Recording": None})],
    )

    report = import_excel(path)

    tournament_errors = errors_for(report, "tournament")
    from_videos = next(e for e in tournament_errors if e["sheet"] == SHEET_VIDEOS)
    assert from_videos["label"] == "Ohne Datum" and from_videos["rows"] == [2]
    assert {e["field"] for e in from_videos["errors"]} == {"date_of_recording"}
    from_sheet = next(e for e in tournament_errors if e["sheet"] == SHEET_TOURNAMENTS)
    assert from_sheet["label"] == "Ohne Video" and from_sheet["rows"] == [3]

    [video_error] = errors_for(report, "video")
    assert [(e["field"], e["code"]) for e in video_error["errors"]] == [
        ("tournament", "invalid_reference")]
    assert db.session.scalars(select(Tournament)).all() == []


def test_tournament_per_name_and_city(xlsx):
    path = xlsx(tournaments=[{"Tournament Name": "NRW WL", "City/Ort": "#REF!"}], videos=[
        video(Tournament="NRW WL", City="Hagen"),
        video(Link="https://youtu.be/two", Tournament="NRW WL", City="Bochum",
              **{"Date of Recording": datetime(2019, 12, 1)}),
    ])

    report = import_excel(path)

    assert report.errors == []
    tournaments = db.session.scalars(select(Tournament).order_by(Tournament.start_date)).all()
    assert [(t.city, t.start_date) for t in tournaments] == [
        ("Hagen", date(2019, 8, 10)), ("Bochum", date(2019, 12, 1))]


def test_duplicates_in_sheets(xlsx):
    path = xlsx(
        channels=CHANNELS + [{"Link": "https://www.youtube.com/@ae", "name": "ae²ae³"}],
        teams=TEAMS + [{"Teamname": "Pink Pain ", "City/Ort": "Mainz"},  # gleich -> still
                       {"Teamname": "Gossenhauer", "City/Ort": "Bamberg"}],
        videos=[video(), video(Videoname="anderer Name")],
    )

    report = import_excel(path)

    found = {(e["sheet"], e["rows"][0], e["errors"][0]["code"]) for e in report.errors}
    assert found == {(SHEET_CHANNELS, 3, "duplicate"), (SHEET_TEAMS, 5, "duplicate"),
                     (SHEET_VIDEOS, 3, "duplicate")}
    assert report.created == {"channels": 1, "teams": 2, "tournaments": 1, "videos": 1}


def test_team_name_differing_only_in_accents_is_reported(xlsx):
    make_team(name="Legión")
    db.session.commit()
    path = xlsx(teams=TEAMS + [{"Teamname": "Legion"}])

    report = import_excel(path)

    [error] = errors_for(report, "team")
    assert error["label"] == "Legion" and error["errors"][0]["code"] == "duplicate"
    assert db.session.scalars(select(Team).where(Team.name == "Legion")).one().name == "Legión"


def test_dry_run_saves_nothing(xlsx):
    report = import_excel(xlsx(videos=[video()]), dry_run=True)

    assert report.created["videos"] == 1
    assert db.session.scalars(select(Channel)).all() == []


def test_missing_sheet(tmp_path):
    wb = Workbook()
    wb.save(tmp_path / "leer.xlsx")

    with pytest.raises(ExcelImportError, match="DATA-Channels"):
        import_excel(tmp_path / "leer.xlsx")


def test_cli_lists_errors_and_writes_report(runner, xlsx, tmp_path):
    path = xlsx(videos=[video(), video(Link="https://youtu.be/b", Channel="Julinho9")])
    report_file = tmp_path / "fehler.json"

    result = runner.invoke(args=["import-excel", str(path), "--report", str(report_file)])

    assert result.exit_code == 0, result.output
    assert "DATA-Videos Zeile 3" in result.output
    assert "Channel 'Julinho9' does not exist" in result.output
    assert "videos: 1" in result.output and "fehlerhafte Einträge: 1" in result.output
    assert "Julinho9" in report_file.read_text(encoding="utf-8")
