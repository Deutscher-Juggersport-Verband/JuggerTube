"""Neue Videos über den RSS-Feed der Kanäle importieren (täglich per Cron).

    python -m importers.youtube_feed

Legt keine Kanäle an; fehlt ein Kanal, landen seine Videos in der Fehlerliste.
"""

from __future__ import annotations

import sys

from .run import Report, import_videos, main
from .youtube import feed_videos

SCRIPT = "youtube_feed"


def collect(config, client, report: Report, *, session=None) -> None:
    videos = []
    for channel_id in config.channel_ids:
        videos += feed_videos(channel_id, session=session)
    import_videos(client, videos, report)


def run(env=None) -> int:
    return main(SCRIPT, collect, needs_youtube_api_key=False, env=env)


if __name__ == "__main__":
    sys.exit(run())
