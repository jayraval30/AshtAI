"""0010 add chart_readings cache table

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-09

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = '0010'
down_revision: Union[str, None] = '0009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'chart_readings',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('profile_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('chart_snapshot_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('language', sa.String(length=10), nullable=False),
        sa.Column('focus', sa.String(length=50), nullable=False),
        sa.Column('prompt_version', sa.String(length=50), nullable=False),
        sa.Column('reading_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('evidence_json', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('is_fallback', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.ForeignKeyConstraint(['chart_snapshot_id'], ['chart_snapshots.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['profile_id'], ['birth_profiles.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'chart_snapshot_id',
            'language',
            'focus',
            'prompt_version',
            name='uq_chart_readings_cache_key',
        ),
    )
    op.create_index('ix_chart_readings_user_id', 'chart_readings', ['user_id'])
    op.create_index('ix_chart_readings_profile_id', 'chart_readings', ['profile_id'])
    op.create_index('ix_chart_readings_chart_snapshot_id', 'chart_readings', ['chart_snapshot_id'])


def downgrade() -> None:
    op.drop_index('ix_chart_readings_chart_snapshot_id', table_name='chart_readings')
    op.drop_index('ix_chart_readings_profile_id', table_name='chart_readings')
    op.drop_index('ix_chart_readings_user_id', table_name='chart_readings')
    op.drop_table('chart_readings')
