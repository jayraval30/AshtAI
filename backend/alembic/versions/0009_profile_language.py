"""0009 add language to birth_profiles

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-08

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = '0009'
down_revision: Union[str, None] = '0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'birth_profiles',
        sa.Column('language', sa.String(length=10), server_default='en', nullable=False),
    )


def downgrade() -> None:
    op.drop_column('birth_profiles', 'language')
