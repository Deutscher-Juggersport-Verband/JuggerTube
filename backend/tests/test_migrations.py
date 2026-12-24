from datetime import date

from flask_migrate import downgrade, upgrade

from app.extensions import db
from app.models import VideoCategoriesEnum

from .factories import make_tournament, make_video


def test_matches_without_recording_date_get_tournament_start(app):
    tournament = make_tournament(start_date=date(2025, 6, 14), end_date=date(2025, 6, 15))
    match = VideoCategoriesEnum.MATCH
    videos = [
        make_video(category=match, tournament=tournament),
        make_video(category=match, tournament=tournament, date_of_recording=date(2025, 6, 15)),
        make_video(category=match),
        make_video(category=VideoCategoriesEnum.HIGHLIGHTS, tournament=tournament),
    ]
    db.session.commit()

    downgrade(revision="e5b8f2a4c1d3")
    upgrade()

    db.session.expire_all()
    assert [v.date_of_recording for v in videos] == [date(2025, 6, 14), date(2025, 6, 15), None, None]
