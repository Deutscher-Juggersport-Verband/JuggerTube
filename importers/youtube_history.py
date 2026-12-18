"""Import aller bisherigen Videos von Kanälen über die YouTube Data API v3.

    python -m importers.youtube_history --channel <Kanal-ID> [--channel <Kanal-ID> …]
    python -m importers.youtube_history      # alle Kanäle mit täglichem Import

Legt fehlende Kanäle an. Kann ohne Schaden erneut laufen (vorhandene Videos werden übersprungen).
"""

from __future__ import annotations

import argparse
import sys
from functools import partial

from .links import channel_link
from .run import Failure, Report, import_reason, import_videos, main
from .youtube import DataApi

SCRIPT = "youtube_history"


def collect(config, client, report: Report, *, channel_ids: list[str] | None = None,
            session=None) -> None:
    if not channel_ids:
        channel_ids = client.auto_import_channels()
        report.notes.append(f"Kanäle mit täglichem Import: {len(channel_ids)}")
    if not channel_ids:
        return
    api = DataApi(config.youtube_api_key, session=session)
    channels = api.channels(channel_ids)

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


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m importers.youtube_history", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--channel", action="append", default=[], metavar="KANAL_ID",
                        help="YouTube-Kanal-ID (UC…), mehrfach möglich; ohne: alle Kanäle mit täglichem Import")
    return parser.parse_args(argv)


def run(env=None, argv: list[str] | None = None) -> int:
    channel_ids = [c.strip() for c in parse_args(argv or []).channel if c.strip()]
    return main(SCRIPT, partial(collect, channel_ids=channel_ids), needs_youtube_api_key=True, env=env)


if __name__ == "__main__":
    sys.exit(run(argv=sys.argv[1:]))
