import pytest

from app.ratelimit import SlidingWindowLimiter

from .factories import bearer, login, make_account, make_api_key
from app.models import UserRoleEnum


def test_sliding_window():
    now = [0.0]
    limiter = SlidingWindowLimiter(clock=lambda: now[0])
    assert all(limiter.hit("a", 3) is None for _ in range(3))
    assert limiter.hit("a", 3) == pytest.approx(60)
    assert limiter.hit("b", 3) is None  # eigener Zähler
    now[0] = 59.9
    assert limiter.hit("a", 3) == pytest.approx(0.1)
    now[0] = 60.0
    assert limiter.hit("a", 3) is None


def test_key_limited_to_60_per_minute(client):
    key, _ = make_api_key(make_account(role=UserRoleEnum.MODERATOR))
    statuses = [client.get("/api/videos", headers=bearer(key)).status_code for _ in range(61)]
    assert statuses[:60] == [200] * 60
    assert statuses[60] == 429
    response = client.get("/api/videos", headers=bearer(key))
    assert response.get_json()["errors"][0]["code"] == "rate_limited"
    assert 1 <= int(response.headers["Retry-After"]) <= 60
    # ohne Key lesend weiterhin unbegrenzt
    assert client.get("/api/videos").status_code == 200


def test_anonymous_writes_limited_to_30_per_minute_per_ip(client):
    def post(ip):
        return client.post("/api/auth/password-reset", json={"email": "a@example.org"},
                           environ_base={"REMOTE_ADDR": ip}).status_code

    assert all(post("10.0.0.1") != 429 for _ in range(30))
    assert post("10.0.0.1") == 429
    assert post("10.0.0.2") != 429  # andere IP
    assert all(client.get("/api/videos").status_code == 200 for _ in range(40))  # lesend unbegrenzt


def test_session_requests_are_unlimited(client):
    login(client, make_account())
    assert all(
        client.patch("/api/account", json={"name": "X"}).status_code == 200 for _ in range(40)
    )


def test_client_ip_from_proxy_header(client):
    def post(forwarded):
        return client.post("/api/auth/password-reset", json={"email": "a@example.org"},
                           headers={"X-Forwarded-For": forwarded}).status_code

    for _ in range(30):
        post("192.0.2.1")
    assert post("192.0.2.1") == 429
    assert post("192.0.2.2") != 429


def test_rate_limit_can_be_disabled(app, client):
    app.config["RATE_LIMIT_ENABLED"] = False
    try:
        assert all(
            client.post("/api/auth/password-reset", json={"email": "a@example.org"}).status_code != 429
            for _ in range(35)
        )
    finally:
        app.config["RATE_LIMIT_ENABLED"] = True
