import json

import pytest
import responses

from importers.juggertube import ApiFailure, JuggertubeClient

from .conftest import API


def client(sleeps=None):
    return JuggertubeClient(API, "jt_test", sleep=(sleeps.append if sleeps is not None else lambda s: None))


def _echo_import(request):
    videos = json.loads(request.body)["videos"]
    return 200, {}, json.dumps({"videos": [{"index": i, "result": "created", "id": i} for i in range(len(videos))],
                                "summary": {}})


@responses.activate
def test_import_in_batches_of_500_with_bearer_key():
    responses.add_callback(responses.POST, f"{API}/import", callback=_echo_import)
    results = client().import_entries("videos", [{"name": str(i)} for i in range(1201)])

    sizes = [len(json.loads(c.request.body)["videos"]) for c in responses.calls]
    assert sizes == [500, 500, 201]
    assert len(results) == 1201
    assert all(c.request.headers["Authorization"] == "Bearer jt_test" for c in responses.calls)


@responses.activate
def test_rate_limit_waits_for_retry_after():
    responses.get(f"{API}/videos/links", status=429, headers={"Retry-After": "17"},
                  json={"errors": [{"code": "rate_limited", "message": "x"}]})
    responses.get(f"{API}/videos/links", json={"items": ["https://youtu.be/a"]})
    sleeps = []
    assert client(sleeps).video_links() == ["https://youtu.be/a"]
    assert sleeps == [17.0]


@responses.activate
def test_rate_limit_gives_up_after_retries():
    responses.get(f"{API}/teams/options", status=429, headers={"Retry-After": "1"}, json={})
    with pytest.raises(ApiFailure, match="HTTP 429"):
        client().teams()


@responses.activate
def test_invalid_key_is_failure_with_error_code():
    responses.get(f"{API}/videos/links", status=401,
                  json={"errors": [{"code": "invalid_api_key", "message": "Ungültiger API-Key."}]})
    with pytest.raises(ApiFailure, match="invalid_api_key"):
        client().video_links()


def test_unreachable_api_is_failure():
    with pytest.raises(ApiFailure, match="nicht erreichbar"):
        JuggertubeClient("http://127.0.0.1:9/api", "k").teams()


@responses.activate
def test_missing_result_becomes_error():
    responses.post(f"{API}/import", json={"videos": []})
    assert client().import_entries("videos", [{}])[0]["result"] == "error"
