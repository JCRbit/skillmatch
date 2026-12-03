"""Persist immutable matching run snapshots.

Revision ID: d7e8f9a0b1c2
Revises: c7d8e9f0a1b2
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d7e8f9a0b1c2"
down_revision: str | Sequence[str] | None = "c7d8e9f0a1b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the append-only match run history table and lookup indexes."""
    op.create_table(
        "match_runs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("vacancy_id", sa.Integer(), nullable=False),
        sa.Column("rule_version", sa.String(length=80), nullable=False),
        sa.Column("input_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("run_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidate_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["vacancy_id"], ["vacancies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_match_runs_candidate_vacancy_run_at",
        "match_runs",
        ["candidate_id", "vacancy_id", "run_at"],
    )
    op.create_index(
        "ix_match_runs_input_lookup",
        "match_runs",
        ["candidate_id", "vacancy_id", "rule_version", "input_fingerprint"],
    )


def downgrade() -> None:
    """Drop the indexes and match run history table."""
    op.drop_index("ix_match_runs_input_lookup", table_name="match_runs")
    op.drop_index("ix_match_runs_candidate_vacancy_run_at", table_name="match_runs")
    op.drop_table("match_runs")
