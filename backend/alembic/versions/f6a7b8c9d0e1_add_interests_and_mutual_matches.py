"""add the interest and mutual match tables.

Revision ID: f6a7b8c9d0e1
Revises: e5f6a7b8c9d0
Create Date: 2026-11-30 08:00:00.000000

Two tables, no data migration: a match is derived, so it can always be rebuilt by asking both
parties to express interest again. The downgrade drops them in reverse order and leaves the rest of
the schema untouched.

The value lists are a frozen copy of the vocabularies at the time of this revision; a test checks
that they agree with the models.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "f6a7b8c9d0e1"
down_revision: str | Sequence[str] | None = "e5f6a7b8c9d0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INTEREST_ACTORS: tuple[str, ...] = ("company", "candidate")
INTEREST_STATES: tuple[str, ...] = ("active", "withdrawn")
MATCH_STATES: tuple[str, ...] = ("active", "closed")


def _quoted(values: Sequence[str]) -> str:
    """Render values as a SQL list: ``'a', 'b'``."""
    return ", ".join(f"'{value}'" for value in values)


def upgrade() -> None:
    """Create ``interests`` and ``mutual_matches``."""
    op.create_table(
        "interests",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("vacancy_id", sa.Integer(), nullable=False),
        sa.Column("actor", sa.String(length=10), nullable=False),
        sa.Column("state", sa.String(length=10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(f"actor IN ({_quoted(INTEREST_ACTORS)})", name="ck_interests_actor"),
        sa.CheckConstraint(f"state IN ({_quoted(INTEREST_STATES)})", name="ck_interests_state"),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidate_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["vacancy_id"], ["vacancies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "company_id",
            "candidate_id",
            "vacancy_id",
            "actor",
            name="uq_interests_company_id_candidate_id_vacancy_id_actor",
        ),
    )
    op.create_index(op.f("ix_interests_candidate_id"), "interests", ["candidate_id"])
    op.create_index(op.f("ix_interests_company_id"), "interests", ["company_id"])
    op.create_index(
        "ix_interests_candidate_id_vacancy_id", "interests", ["candidate_id", "vacancy_id"]
    )
    op.create_index("ix_interests_vacancy_id_state", "interests", ["vacancy_id", "state"])

    op.create_table(
        "mutual_matches",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("vacancy_id", sa.Integer(), nullable=False),
        sa.Column("actor", sa.String(length=10), nullable=False),
        sa.Column("state", sa.String(length=10), nullable=False),
        sa.Column("contact_released", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(f"state IN ({_quoted(MATCH_STATES)})", name="ck_mutual_matches_state"),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidate_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["vacancy_id"], ["vacancies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "candidate_id", "vacancy_id", name="uq_mutual_matches_candidate_id_vacancy_id"
        ),
    )
    op.create_index(op.f("ix_mutual_matches_vacancy_id"), "mutual_matches", ["vacancy_id"])
    op.create_index(
        "ix_mutual_matches_candidate_id_state", "mutual_matches", ["candidate_id", "state"]
    )
    op.create_index("ix_mutual_matches_company_id_state", "mutual_matches", ["company_id", "state"])


def downgrade() -> None:
    """Drop the match first, then the interests: the reverse order of the upgrade."""
    op.drop_index("ix_mutual_matches_company_id_state", table_name="mutual_matches")
    op.drop_index("ix_mutual_matches_candidate_id_state", table_name="mutual_matches")
    op.drop_index(op.f("ix_mutual_matches_vacancy_id"), table_name="mutual_matches")
    op.drop_table("mutual_matches")
    op.drop_index("ix_interests_vacancy_id_state", table_name="interests")
    op.drop_index("ix_interests_candidate_id_vacancy_id", table_name="interests")
    op.drop_index(op.f("ix_interests_company_id"), table_name="interests")
    op.drop_index(op.f("ix_interests_candidate_id"), table_name="interests")
    op.drop_table("interests")
