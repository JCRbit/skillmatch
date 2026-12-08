"""Merge auth recovery and cross-functional experience heads.

Revision ID: f1a2b3c4d5e6
Revises: b3f4c5d6e7a8, 8ba2f83be565
Create Date: 2026-12-09 00:00:00.000000

"""
from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, Sequence[str], None] = ("b3f4c5d6e7a8", "8ba2f83be565")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
