"""Videokategorie analysis

Revision ID: e5b8f2a4c1d3
Revises: d7a3c91e5b20
Create Date: 2026-12-18 18:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e5b8f2a4c1d3'
down_revision = 'd7a3c91e5b20'
branch_labels = None
depends_on = None

BISHERIGE_WERTE = ['awards', 'highlights', 'match', 'other', 'podcast', 'reports', 'song',
                   'sparbuilding', 'training']
NEUE_WERTE = ['analysis', *BISHERIGE_WERTE]


def _category(werte):
    return sa.Enum(*werte, name='videocategoriesenum')


def upgrade():
    with op.batch_alter_table('videos', schema=None) as batch_op:
        batch_op.alter_column('category', existing_type=_category(BISHERIGE_WERTE),
                              type_=_category(NEUE_WERTE), existing_nullable=False)


def downgrade():
    # Analyse-Videos werden wieder „other“; „other“ hatte vorher kein Turnier
    op.execute("UPDATE videos SET category = 'other' WHERE category = 'analysis'")
    op.execute("UPDATE videos SET tournament_id = NULL WHERE category = 'other'")
    with op.batch_alter_table('videos', schema=None) as batch_op:
        batch_op.alter_column('category', existing_type=_category(NEUE_WERTE),
                              type_=_category(BISHERIGE_WERTE), existing_nullable=False)
