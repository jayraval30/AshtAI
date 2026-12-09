"""0008 places table for offline geonames

Revision ID: 0008
Revises: 0007
Create Date: 2026-10-11

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = '0008'
down_revision: Union[str, None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table(
        'places',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('state', sa.String(length=255), nullable=True),
        sa.Column('country', sa.String(length=100), nullable=False),
        sa.Column('lat', sa.Float(), nullable=False),
        sa.Column('long', sa.Float(), nullable=False),
        sa.Column('timezone', sa.String(length=100), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_places_name', 'places', ['name'])
    op.create_index('idx_places_country', 'places', ['country'])

def downgrade() -> None:
    op.drop_index('idx_places_country', table_name='places')
    op.drop_index('idx_places_name', table_name='places')
    op.drop_table('places')
