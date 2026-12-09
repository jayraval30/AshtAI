"""0002 birth profiles and charts

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-11

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = '0002'
down_revision: Union[str, None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'birth_profiles',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('birth_date', sa.Date(), nullable=False),
        sa.Column('birth_time', sa.Time(), nullable=False),
        sa.Column('place', sa.String(length=255), nullable=False),
        sa.Column('latitude', sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column('longitude', sa.Numeric(precision=9, scale=6), nullable=False),
        sa.Column('timezone', sa.String(length=100), nullable=False),
        sa.Column('birth_time_accuracy', sa.String(length=50), server_default='exact', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_birth_profiles_user', 'birth_profiles', ['user_id'])

    op.create_table(
        'calc_settings',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('ayanamsa', sa.String(length=50), nullable=False),
        sa.Column('house_system', sa.String(length=50), nullable=False),
        sa.Column('dasha_system', sa.String(length=50), nullable=False),
        sa.Column('version', sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )

    op.create_table(
        'engine_versions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('version_tag', sa.String(length=50), nullable=False),
        sa.Column('git_commit', sa.String(length=100), nullable=True),
        sa.Column('deployed_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('version_tag')
    )

    op.create_table(
        'chart_snapshots',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('profile_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('settings_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('engine_version', sa.String(length=50), nullable=False),
        sa.Column('chart_data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.ForeignKeyConstraint(['profile_id'], ['birth_profiles.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['settings_id'], ['calc_settings.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_chart_snapshots_profile', 'chart_snapshots', ['profile_id'])


def downgrade() -> None:
    op.drop_index('idx_chart_snapshots_profile', table_name='chart_snapshots')
    op.drop_table('chart_snapshots')
    op.drop_table('engine_versions')
    op.drop_table('calc_settings')
    op.drop_index('idx_birth_profiles_user', table_name='birth_profiles')
    op.drop_table('birth_profiles')
