"""Require candidate opt-in before serving a match contact.

Revision ID: c7d8e9f0a1b2
Revises: a7b8c9d0e1f2
Create Date: 2026-12-01 12:00:00.000000

Existing active matches were created with contact_released=True by B-07. Clear that derived gate
so those candidates can make an explicit, match-specific choice under F-09.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "c7d8e9f0a1b2"
down_revision: str | Sequence[str] | None = "a7b8c9d0e1f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Hide contact from existing active matches until the candidate opts in."""
    op.execute("UPDATE mutual_matches SET contact_released = false WHERE state = 'active'")


def downgrade() -> None:
    """Restore B-07's automatic release behavior for active matches."""
    op.execute("UPDATE mutual_matches SET contact_released = true WHERE state = 'active'")
