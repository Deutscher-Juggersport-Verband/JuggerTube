"""Neue Videos über den RSS-Feed der Kanäle importieren (täglich per Cron).

    python -m importers.youtube_feed

Kanäle: alle, bei denen in Juggertube „täglich importieren“ eingeschaltet ist
(GET /api/channels/auto-import). Legt keine Kanäle an. Fällt der RSS-Feed aus, kommen die
neuesten Videos über die YouTube Data API, sofern YOUTUBE_API_KEY gesetzt ist.
"""

from __future__ import annotations

import sys

from .run import Report, import_videos, main
from .youtube import FEED_SIZE, DataApi, SourceError, feed_videos

SCRIPT = "youtube_feed"


def collect(config, client, report: Report, *, session=None) -> None:
    channel_ids = client.auto_import_channels()
    report.notes.append(f"Kanäle mit täglichem Import: {len(channel_ids)}")
    videos = []
    api = None  # nach dem ersten Ausfall des Feeds: Data API für alle übrigen Kanäle
    for channel_id in channel_ids:
        if api is None:
            try:
                videos += feed_videos(channel_id, session=session)
                continue
            except SourceError as exc:
                if not config.youtube_api_key:
                    raise
                report.notes.append(f"RSS-Feed ausgefallen, Data API verwendet ({exc})")
                api = DataApi(config.youtube_api_key, session=session)
        [channel] = api.channels([channel_id])
        videos += api.uploads(channel, latest=FEED_SIZE)
    import_videos(client, videos, report)


def run(env=None) -> int:
    return main(SCRIPT, collect, needs_youtube_api_key=False, env=env)


if __name__ == "__main__":
    sys.exit(run())
