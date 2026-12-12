"""0012 add match_results cache table

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-12

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0012"
down_revision: Union[str, None] = "0011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "match_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("profile_a_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("profile_b_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_a_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_b_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("engine_version", sa.String(length=50), nullable=False),
        sa.Column("language", sa.String(length=10), nullable=False),
        sa.Column("prompt_version", sa.String(length=50), nullable=False),
        sa.Column("result_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("narrative_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("is_fallback", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        sa.ForeignKeyConstraint(["profile_a_id"], ["birth_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["profile_b_id"], ["birth_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_a_id"], ["chart_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_b_id"], ["chart_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "snapshot_a_id",
            "snapshot_b_id",
            "engine_version",
            "language",
            "prompt_version",
            name="uq_match_results_cache_key",
        ),
    )
    op.create_index("ix_match_results_user_id", "match_results", ["user_id"])
    op.create_index("ix_match_results_profile_a_id", "match_results", ["profile_a_id"])
    op.create_index("ix_match_results_profile_b_id", "match_results", ["profile_b_id"])
    op.create_index("ix_match_results_snapshot_a_id", "match_results", ["snapshot_a_id"])
    op.create_index("ix_match_results_snapshot_b_id", "match_results", ["snapshot_b_id"])


def downgrade() -> None:
    op.drop_index("ix_match_results_snapshot_b_id", table_name="match_results")
    op.drop_index("ix_match_results_snapshot_a_id", table_name="match_results")
    op.drop_index("ix_match_results_profile_b_id", table_name="match_results")
    op.drop_index("ix_match_results_profile_a_id", table_name="match_results")
    op.drop_index("ix_match_results_user_id", table_name="match_results")
    op.drop_table("match_results")
