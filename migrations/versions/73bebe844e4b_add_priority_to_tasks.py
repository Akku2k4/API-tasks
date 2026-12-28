"""add priority to tasks

Revision ID: 73bebe844e4b
Revises: 
Create Date: 2026-12-28 11:40:22.791697

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '73bebe844e4b'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.execute("ALTER TABLE tasks ADD COLUMN priority INTEGER NOT NULL DEFAULT 1")

def downgrade() -> None:
    op.execute("ALTER TABLE tasks DROP COLUMN priority")