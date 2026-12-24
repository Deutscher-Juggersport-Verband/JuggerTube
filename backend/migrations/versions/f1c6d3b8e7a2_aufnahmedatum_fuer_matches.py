"""Aufnahmedatum für Matches aus dem Turnier

Revision ID: f1c6d3b8e7a2
Revises: e5b8f2a4c1d3
Create Date: 2026-12-24 12:00:00.000000

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'f1c6d3b8e7a2'
down_revision = 'e5b8f2a4c1d3'
branch_labels = None
depends_on = None


def upgrade():
    # Matches ohne Aufnahmedatum erhalten das Startdatum ihres Turniers (wie beim Import)
    op.execute("""
        UPDATE videos
        SET date_of_recording = (
            SELECT tournaments.start_date FROM tournaments WHERE tournaments.id = videos.tournament_id
        )
        WHERE category = 'match' AND date_of_recording IS NULL AND tournament_id IS NOT NULL
    """)


def downgrade():
    # Ergänzte Daten sind nicht von eingetragenen zu unterscheiden und bleiben erhalten
    pass
