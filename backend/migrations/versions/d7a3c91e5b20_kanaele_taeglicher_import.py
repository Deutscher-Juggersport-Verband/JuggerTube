"""Kanäle: Schalter für den täglichen Import

Revision ID: d7a3c91e5b20
Revises: c4e1a7b2d9f0
Create Date: 2026-12-18 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd7a3c91e5b20'
down_revision = 'c4e1a7b2d9f0'
branch_labels = None
depends_on = None

# Bisher in YOUTUBE_CHANNEL_IDS (.env.example, deploy/env.server.example); diese Kanäle
# werden weiter täglich importiert, sofern sie mit diesem Link angelegt sind.
BISHERIGE_KANAELE = [
    'UCIp0Z0R5BNYoRTFG-1s5Y9g',
    'UC1EXd2J8aqwiKC64yvIMKGQ',
    'UCvdd5RoFdmzJhBTeesXZ6og',
]


def upgrade():
    with op.batch_alter_table('channels', schema=None) as batch_op:
        batch_op.add_column(sa.Column('auto_import', sa.Boolean(), nullable=False,
                                      server_default=sa.false()))

    channels = sa.table('channels', sa.column('channel_link', sa.String), sa.column('is_deleted', sa.Boolean),
                        sa.column('auto_import', sa.Boolean))
    links = [f'https://www.youtube.com/channel/{channel_id}' for channel_id in BISHERIGE_KANAELE]
    op.execute(channels.update()
               .where(channels.c.channel_link.in_(links), channels.c.is_deleted.is_(sa.false()))
               .values(auto_import=True))


def downgrade():
    with op.batch_alter_table('channels', schema=None) as batch_op:
        batch_op.drop_column('auto_import')
