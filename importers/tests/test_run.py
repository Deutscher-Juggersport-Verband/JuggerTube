"""Ganze Läufe beider Skripte; alle HTTP-Aufrufe gemockt (YouTube, Juggertube, Telegram)."""

import json

import responses

from importers import youtube_feed, youtube_history
from importers.youtube import DATA_API, FEED_URL

from .conftest import API, TEAMS, TOURNAMENTS, fixture_json, fixture_text

TELEGRAM = "https://api.telegram.org/bot123:abc/sendMessage"


def auto_import(*channel_ids):
    return {"items": [{"id": i, "name": f"Kanal {i}", "channel_link": f"https://www.youtube.com/channel/{c}",
                       "auto_import": True, "is_deleted": False, "youtube_channel_id": c}
                      for i, c in enumerate(channel_ids, start=1)]}


def mock_juggertube(links=(), import_result=None, channels=("UC1EXd2J8aqwiKC64yvIMKGQ",)):
    responses.get(f"{API}/channels/auto-import", json=auto_import(*channels))
    responses.get(f"{API}/videos/links", json={"items": list(links)})
    responses.get(f"{API}/teams/options", json={"items": TEAMS})
    responses.get(f"{API}/tournaments/options", json={"items": TOURNAMENTS})

    def answer(request):
        body = json.loads(request.body)
        (kind, entries), = body.items()
        result = import_result or (lambda kind, i, entry: {"index": i, "result": "created", "id": 100 + i})
        return 200, {}, json.dumps({kind: [result(kind, i, e) for i, e in enumerate(entries)], "summary": {}})

    responses.add_callback(responses.POST, f"{API}/import", callback=answer)
    responses.post(TELEGRAM, json={"ok": True})


def imported(kind="videos"):
    return [e for c in responses.calls if c.request.url == f"{API}/import"
            for e in json.loads(c.request.body).get(kind, [])]


def telegram_text():
    return "\n".join(json.loads(c.request.body)["text"] for c in responses.calls if c.request.url == TELEGRAM)


@responses.activate
def test_feed_run_imports_matches_and_reports_failures(env, capsys):
    responses.get(FEED_URL, body=fixture_text("feed.xml"))
    mock_juggertube(links=["https://youtu.be/vidExisting", "https://vimeo.com/123"])

    assert youtube_feed.run(env) == 0

    assert imported() == [{
        "name": "DUAL CAM Anima Equorum gegen Schergen von Monasteria | 27. Deutsche Meisterschaft 2026 [Jugger]",
        "category": "match",
        "game_system": "sets",
        "video_link": "https://www.youtube.com/watch?v=vidDualCam1",
        "upload_date": "2026-06-21",
        "channel_link": "https://www.youtube.com/channel/UC1EXd2J8aqwiKC64yvIMKGQ",
        "team_one": "Anima Equorum",
        "team_two": "Schergen von Monasteria",
        "tournament": {"name": "Deutsche Meisterschaft", "start_date": "2026-06-19"},
    }]
    text = telegram_text()
    assert text.startswith("youtube_feed – ")
    assert "Angelegt: 1 (match 1) | übersprungen: 1 | fehlerhaft: 1" in text
    assert "Kanäle mit täglichem Import: 1" in text
    feed_calls = [c.request.url for c in responses.calls if c.request.url.startswith(FEED_URL)]
    assert feed_calls == [f"{FEED_URL}?channel_id=UC1EXd2J8aqwiKC64yvIMKGQ"]
    assert "Nexus vs. Unbekannte Helden | Gussis Rauferei 2026 [Jugger]\n" \
           "https://www.youtube.com/watch?v=vidUnknown1\nGrund: team_not_found (Unbekannte Helden)" in text
    assert "vidExisting" not in text  # vorhandene Videos still übersprungen
    assert capsys.readouterr().out.strip() == text  # auch auf der Konsole


@responses.activate
def test_message_is_sent_without_failures(env):
    responses.get(FEED_URL, body=fixture_text("feed.xml"))
    mock_juggertube(links=["https://www.youtube.com/watch?v=vidUnknown1", "https://youtu.be/vidExisting",
                           "https://m.youtube.com/watch?v=vidDualCam1"])

    assert youtube_feed.run(env) == 0
    assert not any(c.request.url == f"{API}/import" for c in responses.calls)
    text = telegram_text()
    assert "Angelegt: 0 | übersprungen: 3 | fehlerhaft: 0" in text
    assert text.endswith("Keine Fehler.")


@responses.activate
def test_import_errors_are_listed_and_duplicates_are_not(env):
    feed = fixture_text("feed.xml").replace("Unbekannte Helden", "Eclipse")
    responses.get(FEED_URL, body=feed)

    def result(kind, i, entry):
        if entry["video_link"].endswith("vidDualCam1"):
            return {"index": i, "result": "error", "errors": [
                {"field": "channel_link", "code": "not_found", "message": "Kanal nicht gefunden."}]}
        return {"index": i, "result": "skipped", "id": 7}

    mock_juggertube(import_result=result)
    assert youtube_feed.run(env) == 0

    text = telegram_text()
    assert "Angelegt: 0 | übersprungen: 2 | fehlerhaft: 1" in text
    assert "Grund: channel_link: not_found – Kanal nicht gefunden." in text
    assert "vidUnknown1" not in text and "vidExisting" not in text


@responses.activate
def test_abort_is_reported_with_exit_code(env, capsys):
    responses.get(f"{API}/channels/auto-import", status=401,
                  json={"errors": [{"code": "invalid_api_key", "message": "Ungültiger API-Key."}]})
    responses.post(TELEGRAM, json={"ok": True})

    assert youtube_feed.run(env) == 1
    text = telegram_text()
    assert "ABBRUCH" in text and "invalid_api_key" in text
    assert "ABBRUCH" in capsys.readouterr().err


@responses.activate
def test_youtube_unreachable_is_reported(env):
    del env["YOUTUBE_API_KEY"]  # ohne Key kein Ausweichen auf die Data API
    responses.get(f"{API}/channels/auto-import", json=auto_import("UC1EXd2J8aqwiKC64yvIMKGQ"))
    responses.get(FEED_URL, status=500)
    responses.post(TELEGRAM, json={"ok": True})
    assert youtube_feed.run(env) == 1
    assert "HTTP 500" in telegram_text()


@responses.activate
def test_missing_configuration_is_reported(env):
    del env["JT_API_KEY"]
    responses.post(TELEGRAM, json={"ok": True})
    assert youtube_feed.run(env) == 2
    assert "Fehlende Umgebungsvariablen: JT_API_KEY" in telegram_text()


def test_missing_configuration_without_telegram(env, capsys):
    env["TELEGRAM_BOT_TOKEN"] = ""
    assert youtube_feed.run(env) == 2
    assert "TELEGRAM_BOT_TOKEN" in capsys.readouterr().err


@responses.activate
def test_failed_telegram_send_gives_error_exit(env):
    responses.get(FEED_URL, body=fixture_text("feed.xml"))
    mock_juggertube()
    responses.replace(responses.POST, TELEGRAM, status=401, json={"ok": False})
    assert youtube_feed.run(env) == 1


@responses.activate
def test_history_run_creates_channels_and_imports_all_pages(env):
    responses.get(f"{DATA_API}/channels", json=fixture_json("channels.json"))
    responses.get(f"{DATA_API}/playlistItems", json=fixture_json("playlist_page2.json"),
                  match=[responses.matchers.query_param_matcher({"pageToken": "SEITE2"}, strict_match=False)])
    responses.get(f"{DATA_API}/playlistItems", json=fixture_json("playlist_page1.json"))
    mock_juggertube(links=["https://youtu.be/schonda"], channels=())

    assert youtube_history.run(env, ["--channel", "UCIp0Z0R5BNYoRTFG-1s5Y9g"]) == 0

    channel_request = next(c.request for c in responses.calls if c.request.url.startswith(f"{DATA_API}/channels"))
    assert "id=UCIp0Z0R5BNYoRTFG-1s5Y9g&" in channel_request.url
    assert not any(c.request.url == f"{API}/channels/auto-import" for c in responses.calls)

    assert imported("channels") == [
        {"name": "Jugger Media", "channel_link": "https://www.youtube.com/channel/UCIp0Z0R5BNYoRTFG-1s5Y9g"}]
    videos = imported()
    assert [v["video_link"].split("v=")[1] for v in videos] == ["vidNexus01", "vidEclipse1", "vidTraining"]
    assert videos[0]["upload_date"] == "2026-05-31"
    assert videos[0]["tournament"] == {"name": "Gussis Rauferei", "start_date": "2026-05-30"}
    assert videos[1]["team_two"] == "Rigor Mortis"
    text = telegram_text()
    assert text.startswith("youtube_history – ")
    assert "Kanäle angelegt: 1" in text
    # kein Match-Kandidat → als „other“ importiert, nicht in der Fehlerliste
    assert videos[2] == {
        "name": "Trainingsvideo aus Basel",
        "category": "other",
        "video_link": "https://www.youtube.com/watch?v=vidTraining",
        "upload_date": videos[2]["upload_date"],
        "channel_link": "https://www.youtube.com/channel/UCIp0Z0R5BNYoRTFG-1s5Y9g",
    }
    assert "Angelegt: 3 (match 2, other 1) | übersprungen: 0 | fehlerhaft: 0" in text


@responses.activate
def test_history_needs_youtube_api_key(env):
    del env["YOUTUBE_API_KEY"]
    responses.post(TELEGRAM, json={"ok": True})
    assert youtube_history.run(env) == 2
    assert "YOUTUBE_API_KEY" in telegram_text()


@responses.activate
def test_feed_without_auto_import_channels_reads_no_feed(env):
    mock_juggertube(channels=())
    assert youtube_feed.run(env) == 0
    assert not any(c.request.url.startswith(FEED_URL) for c in responses.calls)
    text = telegram_text()
    assert "Kanäle mit täglichem Import: 0" in text
    assert "Angelegt: 0 | übersprungen: 0 | fehlerhaft: 0" in text


@responses.activate
def test_history_without_channel_uses_auto_import_channels(env):
    responses.get(f"{DATA_API}/channels", json=fixture_json("channels.json"))
    responses.get(f"{DATA_API}/playlistItems", json=fixture_json("playlist_page2.json"),
                  match=[responses.matchers.query_param_matcher({"pageToken": "SEITE2"}, strict_match=False)])
    responses.get(f"{DATA_API}/playlistItems", json=fixture_json("playlist_page1.json"))
    mock_juggertube(channels=("UCIp0Z0R5BNYoRTFG-1s5Y9g",))

    assert youtube_history.run(env) == 0

    channel_request = next(c.request for c in responses.calls if c.request.url.startswith(f"{DATA_API}/channels"))
    assert "id=UCIp0Z0R5BNYoRTFG-1s5Y9g&" in channel_request.url
    assert "Kanäle mit täglichem Import: 1" in telegram_text()


@responses.activate
def test_history_with_several_channels(env):
    responses.get(f"{DATA_API}/channels", json={"items": []})
    mock_juggertube(channels=())
    assert youtube_history.run(env, ["--channel", "UCaaa", "--channel", " UCbbb "]) == 1  # unbekannt: Abbruch
    channel_request = next(c.request for c in responses.calls if c.request.url.startswith(f"{DATA_API}/channels"))
    assert "id=UCaaa%2CUCbbb&" in channel_request.url
    assert "Kanal nicht gefunden: UCaaa, UCbbb" in telegram_text()


@responses.activate
def test_non_matches_are_imported_with_their_category(env):
    feed = (fixture_text("feed.xml")
            .replace("DUAL CAM Anima Equorum gegen Schergen von Monasteria | 27. Deutsche Meisterschaft 2026 [Jugger]",
                     "Analyse: Nexus gegen Eclipse Gussis Rauferei 2026 [Jugger]")
            .replace("Nexus vs. Unbekannte Helden | Gussis Rauferei 2026 [Jugger]",
                     "Gussis Rauferei 2026 [Jugger]")
            .replace("FINALE Nexus gegen Eclipse | Gussis Rauferei 2026 [Jugger]",
                     "Tutorial Pompfenbau | Kette"))
    responses.get(FEED_URL, body=feed)
    mock_juggertube()

    assert youtube_feed.run(env) == 0

    videos = {v["video_link"].split("v=")[1]: v for v in imported()}
    assert videos["vidDualCam1"]["category"] == "analysis"
    assert "tournament" not in videos["vidDualCam1"] and "team_one" not in videos["vidDualCam1"]
    # Gesamtvideo: Turnier verknüpft, wenn eindeutig
    assert videos["vidUnknown1"]["category"] == "other"
    assert videos["vidUnknown1"]["tournament"] == {"name": "Gussis Rauferei", "start_date": "2026-05-30"}
    assert videos["vidExisting"]["category"] == "sparbuilding"
    assert videos["vidExisting"]["weapon_type"] == "chain"
    assert "game_system" not in videos["vidExisting"]
    text = telegram_text()
    assert "Angelegt: 3 (analysis 1, other 1, sparbuilding 1) | übersprungen: 0 | fehlerhaft: 0" in text
    assert text.endswith("Keine Fehler.")


@responses.activate
def test_highlights_without_known_tournament_are_imported_without_tournament(env):
    feed = fixture_text("feed.xml").replace(
        "DUAL CAM Anima Equorum gegen Schergen von Monasteria | 27. Deutsche Meisterschaft 2026 [Jugger]",
        "JBB Qwik Highlights 2-2023")
    responses.get(FEED_URL, body=feed)
    mock_juggertube(links=["https://youtu.be/vidUnknown1", "https://youtu.be/vidExisting"])

    assert youtube_feed.run(env) == 0
    assert imported() == [{
        "name": "JBB Qwik Highlights 2-2023",
        "category": "highlights",
        "video_link": "https://www.youtube.com/watch?v=vidDualCam1",
        "upload_date": "2026-06-21",
        "channel_link": "https://www.youtube.com/channel/UC1EXd2J8aqwiKC64yvIMKGQ",
    }]


@responses.activate
def test_malformed_match_title_stays_title_format(env):
    feed = fixture_text("feed.xml").replace(
        "DUAL CAM Anima Equorum gegen Schergen von Monasteria", "Anima Equorum gegenSchergen")
    responses.get(FEED_URL, body=feed)
    mock_juggertube(links=["https://youtu.be/vidUnknown1", "https://youtu.be/vidExisting"])

    assert youtube_feed.run(env) == 0
    assert imported() == []
    assert "Grund: title_format" in telegram_text()


@responses.activate
def test_feed_outage_falls_back_to_data_api(env, youtube_sleeps):
    responses.get(FEED_URL, status=503)
    channel = fixture_json("channels.json")["items"][0]
    for channel_id in ("UCaaa", "UCbbb"):
        responses.get(f"{DATA_API}/channels", json={"items": [{**channel, "id": channel_id}]},
                      match=[responses.matchers.query_param_matcher({"id": channel_id}, strict_match=False)])
    responses.get(f"{DATA_API}/playlistItems", json=fixture_json("playlist_page1.json"))
    mock_juggertube(channels=("UCaaa", "UCbbb"))

    assert youtube_feed.run(env) == 0

    assert [v["video_link"].split("v=")[1] for v in imported()] == ["vidNexus01", "vidEclipse1"]
    assert youtube_sleeps == [5, 30, 120]  # zweiter Kanal geht direkt an die Data API
    pages = [c.request.params for c in responses.calls if c.request.url.startswith(f"{DATA_API}/playlistItems")]
    assert [p["maxResults"] for p in pages] == ["15", "15"]  # nur die neuesten, keine Folgeseiten
    assert "RSS-Feed ausgefallen, Data API verwendet (YouTube: HTTP 503" in telegram_text()


@responses.activate
def test_feed_and_data_api_down_aborts(env):
    responses.get(FEED_URL, status=503)
    responses.get(f"{DATA_API}/channels", status=403)
    mock_juggertube()
    assert youtube_feed.run(env) == 1
    assert "HTTP 403" in telegram_text()
