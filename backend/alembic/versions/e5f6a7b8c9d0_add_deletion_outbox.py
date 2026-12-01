"""add the deletion outbox (jobs and per-destination confirmations).

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-11-28 19:00:00.000000

The value lists are a frozen copy of the vocabularies at the time of this revision; a test checks
that they agree with the model.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e5f6a7b8c9d0"
down_revision: str | Sequence[str] | None = "d4e5f6a7b8c9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JOB_KINDS: tuple[str, ...] = ("profile_erasure", "consent_withdrawal")
PURGE_SCOPES: tuple[str, ...] = ("all", "discovery", "location", "skills")
JOB_STATES: tuple[str, ...] = ("pending", "processing", "completed", "dead")
TARGET_STATES: tuple[str, ...] = ("pending", "confirmed")
FAILURE_CODES: tuple[str, ...] = ("adapter_error", "verification_failed", "unexpected")


def _quoted(values: Sequence[str]) -> str:
    """Render values as a SQL list: ``'a', 'b'``."""
    return ", ".join(f"'{value}'" for value in values)


def upgrade() -> None:
    """Create ``deletion_jobs`` and ``deletion_job_targets``."""
    op.create_table(
        "deletion_jobs",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("scope", sa.String(length=10), nullable=False),
        sa.Column("state", sa.String(length=12), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_failure", sa.String(length=24), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(f"kind IN ({_quoted(JOB_KINDS)})", name="ck_deletion_jobs_kind"),
        sa.CheckConstraint(f"scope IN ({_quoted(PURGE_SCOPES)})", name="ck_deletion_jobs_scope"),
        sa.CheckConstraint(f"state IN ({_quoted(JOB_STATES)})", name="ck_deletion_jobs_state"),
        sa.CheckConstraint(
            f"last_failure IS NULL OR last_failure IN ({_quoted(FAILURE_CODES)})",
            name="ck_deletion_jobs_last_failure",
        ),
        sa.CheckConstraint("attempts >= 0", name="ck_deletion_jobs_attempts"),
        sa.CheckConstraint("max_attempts >= 1", name="ck_deletion_jobs_max_attempts"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id"),
    )
    op.create_index(
        "ix_deletion_jobs_state_next_attempt_at",
        "deletion_jobs",
        ["state", "next_attempt_at"],
        unique=False,
    )
    op.create_table(
        "deletion_job_targets",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("target", sa.String(length=40), nullable=False),
        sa.Column("state", sa.String(length=10), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("last_failure", sa.String(length=24), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            f"state IN ({_quoted(TARGET_STATES)})", name="ck_deletion_job_targets_state"
        ),
        sa.CheckConstraint(
            f"last_failure IS NULL OR last_failure IN ({_quoted(FAILURE_CODES)})",
            name="ck_deletion_job_targets_last_failure",
        ),
        sa.CheckConstraint("attempts >= 0", name="ck_deletion_job_targets_attempts"),
        sa.ForeignKeyConstraint(["job_id"], ["deletion_jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", "target", name="uq_deletion_job_targets_job_id_target"),
    )
    op.create_index(
        op.f("ix_deletion_job_targets_job_id"), "deletion_job_targets", ["job_id"], unique=False
    )


def downgrade() -> None:
    """Drop the outbox tables."""
    op.drop_index(op.f("ix_deletion_job_targets_job_id"), table_name="deletion_job_targets")
    op.drop_table("deletion_job_targets")
    op.drop_index("ix_deletion_jobs_state_next_attempt_at", table_name="deletion_jobs")
    op.drop_table("deletion_jobs")
