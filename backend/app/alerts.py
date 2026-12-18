"""Serverfehler per Telegram melden (zweiter Bot, getrennt vom Bot des Importers).

Jede unbehandelte Exception in einem Request (HTTP 500) erzeugt eine Nachricht mit Umgebung,
Methode, Pfad (ohne Query-String), Fehlertyp, erster Zeile der Fehlermeldung und den
letzten Aufrufstellen des Tracebacks.
Gleiche Fehler (gleicher Typ an gleicher Stelle im Code) werden höchstens einmal pro
ALERT_MIN_INTERVAL_SECONDS gemeldet; die dazwischen unterdrückten werden mitgezählt.
Der Versand läuft in einem eigenen Thread und verzögert die Antwort nicht.
Ohne ALERT_TELEGRAM_BOT_TOKEN und ALERT_TELEGRAM_CHAT_ID ist die Meldung aus.
"""

from __future__ import annotations

import json
import threading
import time
import traceback
import urllib.request
from typing import Callable

from flask import Flask, got_request_exception, request

TELEGRAM_API = "https://api.telegram.org"
MAX_LENGTH = 3500  # Telegram erlaubt 4096 Zeichen pro Nachricht
TRACEBACK_LINES = 12
MESSAGE_LENGTH = 200
TIMEOUT = 10


def send_telegram(token: str, chat_id: str, text: str) -> None:
    body = json.dumps({"chat_id": chat_id, "text": text, "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(f"{TELEGRAM_API}/bot{token}/sendMessage", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:  # noqa: S310 – feste https-URL
        response.read()


class AlertNotifier:
    def __init__(self, token: str, chat_id: str, env_name: str, min_interval: float, *,
                 clock: Callable[[], float] = time.monotonic, run_async: bool = True):
        self.token = token
        self.chat_id = chat_id
        self.env_name = env_name
        self.min_interval = min_interval
        self.clock = clock
        self.run_async = run_async
        self.send: Callable[[str], None] = lambda text: send_telegram(self.token, self.chat_id, text)
        self._lock = threading.Lock()
        self._last_sent: dict[tuple, float] = {}
        self._suppressed: dict[tuple, int] = {}

    def exception(self, method: str, path: str, exc: BaseException) -> bool:
        """Meldet eine Exception, sofern sie nicht gedrosselt ist; True, wenn eine Nachricht rausgeht."""
        key = signature(exc)
        now = self.clock()
        with self._lock:
            last = self._last_sent.get(key)
            if last is not None and now - last < self.min_interval:
                self._suppressed[key] = self._suppressed.get(key, 0) + 1
                return False
            self._last_sent[key] = now
            suppressed = self._suppressed.pop(key, 0)
        self._dispatch(format_message(self.env_name, method, path, exc, suppressed))
        return True

    def _dispatch(self, text: str) -> None:
        def run():
            try:
                self.send(text)
            except Exception as error:  # noqa: BLE001 – Versandfehler dürfen nichts kaputt machen
                print(f"Telegram-Alarm fehlgeschlagen: {type(error).__name__}: {error}", flush=True)

        if self.run_async:
            threading.Thread(target=run, name="telegram-alert", daemon=True).start()
        else:
            run()


def signature(exc: BaseException) -> tuple:
    """Fehlertyp und die Stelle, an der er ausgelöst wurde (Datei, Zeile)."""
    frames = traceback.extract_tb(exc.__traceback__)
    where = (frames[-1].filename, frames[-1].lineno) if frames else ("", 0)
    return (type(exc).__module__, type(exc).__qualname__, *where)


def short_message(exc: BaseException) -> str:
    """Erste Zeile der Fehlermeldung, höchstens MESSAGE_LENGTH Zeichen."""
    first = (str(exc).strip().splitlines() or [""])[0]
    return first if len(first) <= MESSAGE_LENGTH else first[:MESSAGE_LENGTH - 1] + "…"


def format_message(env_name: str, method: str, path: str, exc: BaseException, suppressed: int = 0) -> str:
    lines = [
        f"Juggertube {env_name}: Serverfehler (HTTP 500)",
        f"{method} {path}",
        f"{type(exc).__name__}: {short_message(exc)}",
    ]
    if suppressed:
        lines.append(f"(seit der letzten Meldung {suppressed}× unterdrückt)")
    # Nur die Aufrufstellen; die volle Meldung (z. B. SQL mit Werten) steht im Log des Backends
    trace = "".join(traceback.format_tb(exc.__traceback__)).rstrip().splitlines()
    lines += ["", *trace[-TRACEBACK_LINES:]]
    text = "\n".join(lines)
    return text if len(text) <= MAX_LENGTH else text[:MAX_LENGTH - 1] + "…"


def register_alerts(app: Flask) -> None:
    token, chat_id = app.config.get("ALERT_TELEGRAM_BOT_TOKEN"), app.config.get("ALERT_TELEGRAM_CHAT_ID")
    if not (token and chat_id):
        return
    notifier = AlertNotifier(token, chat_id, app.config["DEPLOY_ENV"], app.config["ALERT_MIN_INTERVAL_SECONDS"])
    app.extensions["alerts"] = notifier

    def on_exception(sender, exception, **extra):
        notifier.exception(request.method, request.path, exception)

    got_request_exception.connect(on_exception, app, weak=False)
