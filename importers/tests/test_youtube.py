from datetime import date

import pytest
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
