"""Serverfehler per Telegram (alerts.py): Drosselung, Nachricht, Anbindung an Requests."""

import json

import pytest

from app import create_app
from app.alerts import AlertNotifier, format_message, signature


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def raise_at_line_a():
    raise ValueError("kaputt A")


def raise_at_line_b():
    raise ValueError("kaputt B")


SQL_MESSAGE = "erste Zeile\nINSERT … 'geheim@example.org'"


def raise_with_details():
    raise RuntimeError(SQL_MESSAGE)


def caught(func) -> BaseException:
    try:
        func()
    except BaseException as exc:  # noqa: BLE001
        return exc
    raise AssertionError("keine Exception")


@pytest.fixture
def notifier():
    clock = Clock()
    n = AlertNotifier("123:abc", "42", "production", 600, clock=clock, run_async=False)
    n.sent = []
    n.send = n.sent.append
    n.clock_ = clock
    return n


def test_same_error_is_throttled_and_suppressed_ones_are_counted(notifier):
    assert notifier.exception("GET", "/api/videos", caught(raise_at_line_a)) is True
    assert notifier.exception("GET", "/api/videos", caught(raise_at_line_a)) is False
    assert notifier.exception("POST", "/api/import", caught(raise_at_line_a)) is False  # gleiche Stelle
    assert len(notifier.sent) == 1

    notifier.clock_.now += 600
    assert notifier.exception("GET", "/api/videos", caught(raise_at_line_a)) is True
    assert len(notifier.sent) == 2
    assert "(seit der letzten Meldung 2× unterdrückt)" in notifier.sent[1]


def test_different_errors_are_reported_separately(notifier):
    notifier.exception("GET", "/a", caught(raise_at_line_a))
    notifier.exception("GET", "/b", caught(raise_at_line_b))
    notifier.exception("GET", "/c", caught(lambda: {}["x"]))
    assert len(notifier.sent) == 3
    assert signature(caught(raise_at_line_a)) != signature(caught(raise_at_line_b))


def test_send_failure_is_swallowed(notifier, capsys):
    def broken(text):
        raise OSError("Netz weg")
    notifier.send = broken
    assert notifier.exception("GET", "/a", caught(raise_at_line_a)) is True
    assert "Telegram-Alarm fehlgeschlagen: OSError: Netz weg" in capsys.readouterr().out


def test_message_content_is_short_and_without_details():
    exc = caught(raise_with_details)
    text = format_message("staging", "POST", "/api/account", exc)
    lines = text.splitlines()
    assert lines[0] == "Juggertube staging: Serverfehler (HTTP 500)"
    assert lines[1] == "POST /api/account"
    assert lines[2] == "RuntimeError: erste Zeile"
    assert "geheim@example.org" not in text
    assert 'File "' in text and "test_alerts.py" in text

    long = format_message("production", "GET", "/x", ValueError("y" * 5000))
    assert "y" * 199 + "…" in long
    assert len(long) <= 3500


# --- Anbindung an die App --------------------------------------------------------


@pytest.fixture
def alert_app(app):
    """Eigene App mit Alarm-Konfiguration; Exceptions werden wie in Produktion zu HTTP 500."""
    alert_app = create_app({
        **{k: app.config[k] for k in ("SQLALCHEMY_DATABASE_URI", "APP_BASE_URL", "UPLOAD_FOLDER")},
        "ALERT_TELEGRAM_BOT_TOKEN": "123:abc",
        "ALERT_TELEGRAM_CHAT_ID": "42",
        "DEPLOY_ENV": "production",
        "PROPAGATE_EXCEPTIONS": False,
        "SESSION_COOKIE_SECURE": False,
    })

    @alert_app.get("/kaputt")
    def broken():
        raise ZeroDivisionError("durch null")

    notifier = alert_app.extensions["alerts"]
    notifier.run_async = False
    notifier.sent = []
    notifier.send = notifier.sent.append
    return alert_app


def test_unhandled_exception_returns_500_json_and_alerts(alert_app):
    client = alert_app.test_client()
    response = client.get("/kaputt?token=geheim")
    assert response.status_code == 500
    assert response.get_json()["errors"][0]["code"] == "internal_server_error"

    sent = alert_app.extensions["alerts"].sent
    assert len(sent) == 1
    assert sent[0].startswith("Juggertube production: Serverfehler (HTTP 500)\nGET /kaputt\n"
                              "ZeroDivisionError: durch null")
    assert "geheim" not in sent[0]  # kein Query-String

    client.get("/kaputt")
    assert len(sent) == 1  # gedrosselt


def test_handled_errors_do_not_alert(alert_app):
    client = alert_app.test_client()
    assert client.get("/api/videos/99999").status_code == 404
    assert client.get("/api/admin/users").status_code == 401
    assert client.get("/gibt-es-nicht").status_code == 404
    assert alert_app.extensions["alerts"].sent == []


def test_alerts_are_off_without_token(app):
    assert "alerts" not in app.extensions


def test_send_telegram_posts_plain_text(monkeypatch):
    from app import alerts

    calls = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"{}"

    def fake_urlopen(req, timeout):
        calls.append((req.full_url, json.loads(req.data), timeout))
        return Response()

    monkeypatch.setattr(alerts.urllib.request, "urlopen", fake_urlopen)
    alerts.send_telegram("123:abc", "42", "Hallo")
    assert calls == [("https://api.telegram.org/bot123:abc/sendMessage",
                      {"chat_id": "42", "text": "Hallo", "disable_web_page_preview": True}, 10)]
