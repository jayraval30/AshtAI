"""0011 add daily_readings cache table

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-11

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = '0011'
down_revision: Union[str, None] = '0010'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'daily_readings',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('profile_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('chart_snapshot_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('reading_date', sa.Date(), nullable=False),
        sa.Column('language', sa.String(length=10), nullable=False),
        sa.Column('prompt_version', sa.String(length=50), nullable=False),
        sa.Column('reading_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('transits_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('is_fallback', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.ForeignKeyConstraint(['chart_snapshot_id'], ['chart_snapshots.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['profile_id'], ['birth_profiles.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'profile_id',
            'reading_date',
            'language',
            'prompt_version',
            name='uq_daily_readings_cache_key',
        ),
    )
    op.create_index('ix_daily_readings_user_id', 'daily_readings', ['user_id'])
    op.create_index('ix_daily_readings_profile_id', 'daily_readings', ['profile_id'])
    op.create_index('ix_daily_readings_reading_date', 'daily_readings', ['reading_date'])


def downgrade() -> None:
    op.drop_index('ix_daily_readings_reading_date', table_name='daily_readings')
    op.drop_index('ix_daily_readings_profile_id', table_name='daily_readings')
    op.drop_index('ix_daily_readings_user_id', table_name='daily_readings')
    op.drop_table('daily_readings')
