"""Ratenbegrenzung (api.md): gleitendes Fenster von 60 Sekunden, Zähler im Speicher des Prozesses.

- mit API-Key: 60 Requests/Minute pro Key
- ohne Key und ohne Session, schreibend: 30 Requests/Minute pro IP
- ohne Key lesend sowie mit Session: unbegrenzt
"""

import math
import threading
import time
from collections import defaultdict, deque

from flask import current_app, g, request

from .errors import ApiError

WINDOW_SECONDS = 60
KEY_LIMIT = 60
IP_WRITE_LIMIT = 30
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class SlidingWindowLimiter:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, bucket: str, limit: int) -> float | None:
        """Zählt einen Request. Gibt None zurück oder, wenn das Limit erreicht ist,
        die Sekunden bis zum nächsten erlaubten Request."""
        now = self._clock()
        with self._lock:
            hits = self._hits[bucket]
            while hits and hits[0] <= now - WINDOW_SECONDS:
                hits.popleft()
            if len(hits) >= limit:
                return hits[0] + WINDOW_SECONDS - now
            hits.append(now)
            return None

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


def limiter() -> SlidingWindowLimiter:
    return current_app.extensions["rate_limiter"]


def check_rate_limit() -> None:
    """before_request, nach load_current_user."""
    if not current_app.config["RATE_LIMIT_ENABLED"]:
        return
    api_key = g.get("api_key")
    if api_key is not None:
        bucket, limit = f"key:{api_key.id}", KEY_LIMIT
    elif g.get("user") is None and request.method in WRITE_METHODS:
        bucket, limit = f"ip:{request.remote_addr}", IP_WRITE_LIMIT
    else:
        return
    wait = limiter().hit(bucket, limit)
    if wait is not None:
        raise ApiError(429, "rate_limited", "Too many requests", retry_after=max(1, math.ceil(wait)))
