from datetime import date

import pytest
import requests
import responses

from importers.youtube import DATA_API, FEED_URL, DataApi, SourceError, feed_videos, utc_date

from .conftest import fixture_json, fixture_text


@responses.activate
def test_data_api_channels_and_all_upload_pages():
    responses.get(f"{DATA_API}/channels", json=fixture_json("channels.json"))
    responses.get(f"{DATA_API}/playlistItems", json=fixture_json("playlist_page1.json"),
                  match=[responses.matchers.query_param_matcher(
                      {"part": "snippet,contentDetails", "playlistId": "UUIp0Z0R5BNYoRTFG-1s5Y9g",
                       "maxResults": "50", "key": "k"})])
    responses.get(f"{DATA_API}/playlistItems", json=fixture_json("playlist_page2.json"),
                  match=[responses.matchers.query_param_matcher({"pageToken": "SEITE2"}, strict_match=False)])

    api = DataApi("k")
    [channel] = api.channels(["UCIp0Z0R5BNYoRTFG-1s5Y9g"])
    assert channel.name == "Jugger Media"
    videos = api.uploads(channel)

    assert [v.video_id for v in videos] == ["vidNexus01", "vidEclipse1", "vidTraining"]
    assert videos[0].published == date(2026, 5, 31)  # Veröffentlichung, nicht Playlist-Datum
    assert videos[1].published == date(2026, 6, 20)
    assert videos[0].channel_id == "UCIp0Z0R5BNYoRTFG-1s5Y9g"


@responses.activate
def test_unknown_channel_aborts():
    responses.get(f"{DATA_API}/channels", json={"items": []})
    with pytest.raises(SourceError, match="UCfehlt"):
        DataApi("k").channels(["UCfehlt"])


@responses.activate
def test_data_api_error_aborts():
    responses.get(f"{DATA_API}/channels", status=403, json={"error": {"message": "quota"}})
    with pytest.raises(SourceError, match="HTTP 403"):
        DataApi("k").channels(["UC1"])


@responses.activate
def test_feed_videos():
    responses.get(FEED_URL, body=fixture_text("feed.xml"), content_type="application/atom+xml")
    videos = feed_videos("UC1EXd2J8aqwiKC64yvIMKGQ")
    assert [v.video_id for v in videos] == ["vidDualCam1", "vidUnknown1", "vidExisting"]
    assert videos[0].title.startswith("DUAL CAM Anima Equorum gegen")
    assert videos[0].channel_id == "UC1EXd2J8aqwiKC64yvIMKGQ"
    assert videos[0].published == date(2026, 6, 21)
    assert responses.calls[0].request.params == {"channel_id": "UC1EXd2J8aqwiKC64yvIMKGQ"}


@responses.activate
def test_invalid_feed_aborts():
    responses.get(FEED_URL, body="<html>")
    with pytest.raises(SourceError):
        feed_videos("UC1")


def test_utc_date():
    assert utc_date("2026-06-01T00:30:00+02:00") == date(2026, 5, 31)
    assert utc_date("2026-06-01T23:30:00Z") == date(2026, 6, 1)


@responses.activate
def test_feed_retries_temporary_server_errors(youtube_sleeps):
    responses.get(FEED_URL, status=503)
    responses.get(FEED_URL, status=500)
    responses.get(FEED_URL, body=fixture_text("feed.xml"), content_type="application/atom+xml")
    assert len(feed_videos("UC1EXd2J8aqwiKC64yvIMKGQ")) == 3
    assert youtube_sleeps == [5, 30]


@responses.activate
def test_feed_retries_connection_errors(youtube_sleeps):
    responses.get(FEED_URL, body=requests.ConnectionError("reset"))
    responses.get(FEED_URL, body=fixture_text("feed.xml"), content_type="application/atom+xml")
    assert len(feed_videos("UC1EXd2J8aqwiKC64yvIMKGQ")) == 3
    assert youtube_sleeps == [5]


@responses.activate
def test_feed_aborts_when_server_error_persists(youtube_sleeps):
    responses.get(FEED_URL, status=503)
    with pytest.raises(SourceError, match="HTTP 503 .* nach 4 Versuchen"):
        feed_videos("UC1")
    assert youtube_sleeps == [5, 30, 120]
    assert len(responses.calls) == 4


@responses.activate
def test_client_errors_are_not_retried(youtube_sleeps):
    responses.get(FEED_URL, status=404)
    with pytest.raises(SourceError, match="HTTP 404"):
        feed_videos("UC1")
    assert youtube_sleeps == []


@responses.activate
def test_api_key_is_not_part_of_error_messages():
    responses.get(f"{DATA_API}/channels", body=requests.ConnectionError("/youtube/v3/channels?key=geheim"))
    with pytest.raises(SourceError) as error:
        DataApi("geheim").channels(["UC1"])
    assert "geheim" not in str(error.value)
