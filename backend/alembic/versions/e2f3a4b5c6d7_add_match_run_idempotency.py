"""Prevent duplicate ordinary match runs under concurrent requests.

Revision ID: e2f3a4b5c6d7
Revises: d7e8f9a0b1c2
Create Date: 2026-12-03
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e2f3a4b5c6d7"
down_revision: str | Sequence[str] | None = "d7e8f9a0b1c2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add a nullable idempotency key and enforce uniqueness across ordinary runs."""
    op.add_column("match_runs", sa.Column("idempotency_key", sa.String(length=64), nullable=True))
    op.create_index(
        "uq_match_runs_idempotency_key",
        "match_runs",
        ["idempotency_key"],
        unique=True,
    )


def downgrade() -> None:
    """Remove the idempotency uniqueness constraint and column."""
    op.drop_index("uq_match_runs_idempotency_key", table_name="match_runs")
    op.drop_column("match_runs", "idempotency_key")
