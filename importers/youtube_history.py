"""Einmaliger Import aller bisherigen Videos der Kanäle über die YouTube Data API v3.

    python -m importers.youtube_history

Legt die Kanäle an. Kann ohne Schaden erneut laufen (vorhandene Videos werden übersprungen).
"""

from __future__ import annotations

import sys

from .links import channel_link
from .run import Failure, Report, import_reason, import_videos, main
from .youtube import DataApi

SCRIPT = "youtube_history"


def collect(config, client, report: Report, *, session=None) -> None:
    api = DataApi(config.youtube_api_key, session=session)
    channels = api.channels(config.channel_ids)

    entries = [{"name": c.name, "channel_link": channel_link(c.channel_id)} for c in channels]
    results = client.import_entries("channels", entries)
    created = sum(1 for r in results if r["result"] == "created")
    report.notes.append(f"Kanäle angelegt: {created} | schon vorhanden: "
                        f"{sum(1 for r in results if r['result'] == 'skipped')}")
    for entry, result in zip(entries, results):
        if result["result"] == "error":
            # Videos dieses Kanals scheitern dann am fehlenden Kanal und erscheinen ebenfalls
            report.failures.append(Failure(f"Kanal {entry['name']}", entry["channel_link"],
                                           import_reason(result)))

    videos = []
    for channel in channels:
        videos += api.uploads(channel)
    import_videos(client, videos, report)


def run(env=None) -> int:
    return main(SCRIPT, collect, needs_youtube_api_key=True, env=env)


if __name__ == "__main__":
    sys.exit(run())
