"""Aliase für Teams und Turniere

Revision ID: c4e1a7b2d9f0
Revises: 88d2ad9fa384
Create Date: 2026-12-11 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c4e1a7b2d9f0'
down_revision = '88d2ad9fa384'
branch_labels = None
depends_on = None


def upgrade():
    # Bestehende Einträge erhalten eine leere Liste (Standard laut datenmodell.md)
    for table in ('teams', 'tournaments'):
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.add_column(sa.Column(
                'aliases', sa.JSON(), nullable=False, server_default=sa.text('(JSON_ARRAY())'),
            ))


def downgrade():
    for table in ('tournaments', 'teams'):
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.drop_column('aliases')
