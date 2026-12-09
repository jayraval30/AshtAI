"""0004 rules and knowledge

Revision ID: 0004
Revises: 0003
Create Date: 2026-10-11

"""
from typing import Sequence, Union

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

from alembic import op
from app.config import settings

revision: str = '0004'
down_revision: Union[str, None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    has_pgvector = bool(
        bind.execute(
            sa.text("SELECT 1 FROM pg_available_extensions WHERE name = 'vector'")
        ).scalar()
    )

    # Enable pgvector (when installed on Postgres) and pg_trgm extensions
    if has_pgvector:
        op.execute('CREATE EXTENSION IF NOT EXISTS vector;')
    op.execute('CREATE EXTENSION IF NOT EXISTS pg_trgm;')

    embedding_col = (
        sa.Column('embedding', Vector(settings.embedding_dim), nullable=True)
        if has_pgvector
        else sa.Column('embedding', postgresql.ARRAY(sa.Float()), nullable=True)
    )

    op.create_table(
        'astro_rules',
        sa.Column('id', sa.String(length=100), nullable=False),
        sa.Column('tradition', sa.String(length=50), nullable=False),
        sa.Column('topic', sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_table(
        'rule_versions',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('rule_id', sa.String(length=100), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('rule_body', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('review_status', sa.String(length=50), server_default='draft', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.ForeignKeyConstraint(['rule_id'], ['astro_rules.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_table(
        'knowledge_documents',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('source', sa.String(length=255), nullable=False),
        sa.Column('author', sa.String(length=255), nullable=False),
        sa.Column('edition', sa.String(length=100), nullable=True),
        sa.Column('tradition', sa.String(length=50), nullable=False),
        sa.Column('language', sa.String(length=10), server_default='en', nullable=False),
        sa.Column('licence', sa.String(length=100), nullable=False),
        sa.Column('review_status', sa.String(length=50), server_default='verified', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    op.create_table(
        'knowledge_chunks',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('chunk_text', sa.Text(), nullable=False),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        embedding_col,
        sa.Column('tsv', postgresql.TSVECTOR(), nullable=True),
        sa.ForeignKeyConstraint(['document_id'], ['knowledge_documents.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_knowledge_chunks_doc', 'knowledge_chunks', ['document_id'])


def downgrade() -> None:
    op.drop_index('idx_knowledge_chunks_doc', table_name='knowledge_chunks')
    op.drop_table('knowledge_chunks')
    op.drop_table('knowledge_documents')
    op.drop_table('rule_versions')
    op.drop_table('astro_rules')
