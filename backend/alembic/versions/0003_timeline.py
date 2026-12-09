"""0003 timeline

Revision ID: 0003
Revises: 0002
Create Date: 2026-10-11

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = '0003'
down_revision: Union[str, None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'dasha_periods',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('chart_snapshot_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('level', sa.Integer(), nullable=False),
        sa.Column('planet', sa.String(length=50), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(['chart_snapshot_id'], ['chart_snapshots.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_dasha_periods_snapshot', 'dasha_periods', ['chart_snapshot_id'])

    op.create_table(
        'timeline_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('profile_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('entry_date', sa.Date(), nullable=False),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('interpretation', sa.Text(), nullable=False),
        sa.Column('rule_ids', postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.ForeignKeyConstraint(['profile_id'], ['birth_profiles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_timeline_entries_profile_date', 'timeline_entries', ['profile_id', 'entry_date'])


def downgrade() -> None:
    op.drop_index('idx_timeline_entries_profile_date', table_name='timeline_entries')
    op.drop_table('timeline_entries')
    op.drop_index('idx_dasha_periods_snapshot', table_name='dasha_periods')
    op.drop_table('dasha_periods')
