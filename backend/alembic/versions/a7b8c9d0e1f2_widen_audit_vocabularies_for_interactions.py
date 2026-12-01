"""widen the audit vocabularies for the interest and match flow (B-07).

Revision ID: a7b8c9d0e1f2
Revises: f6a7b8c9d0e1
Create Date: 2026-11-30 08:30:00.000000

The ``CHECK`` constraints of ``audit_events`` are closed vocabularies, so new actions and resource
types need a new revision that widens them. PostgreSQL cannot alter a check constraint in place:
the old one is dropped and an equivalent one with more values is created. Rows already stored keep
matching the new list, so nothing is rewritten and the downgrade only fails if a row uses one of
the new values, which is the expected behaviour of a closed vocabulary.

The value lists are a frozen copy of the vocabularies at the time of this revision; a test checks
that they agree with the model.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a7b8c9d0e1f2"
down_revision: str | Sequence[str] | None = "f6a7b8c9d0e1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PREVIOUS_ACTIONS: tuple[str, ...] = (
    "auth.registered",
    "auth.login",
    "auth.login_failed",
    "profile.created",
    "profile.deleted",
    "visibility.changed",
    "consent.granted",
    "consent.withdrawn",
    "project.deleted",
    "evidence.reviewed",
    "projection.viewed",
    "company.created",
    "company.updated",
    "company.deleted",
    "vacancy.created",
    "vacancy.updated",
    "vacancy.deleted",
    "audit.read",
    "deletion.completed",
    "deletion.failed",
    "deletion.retried",
)

ACTIONS: tuple[str, ...] = (
    *PREVIOUS_ACTIONS,
    "interest.expressed",
    "interest.withdrawn",
    "match.created",
    "match.closed",
    "contact.released",
)

PREVIOUS_RESOURCE_TYPES: tuple[str, ...] = (
    "user",
    "candidate_profile",
    "project",
    "evidence",
    "company",
    "vacancy",
    "audit_log",
    "deletion_job",
)

RESOURCE_TYPES: tuple[str, ...] = (*PREVIOUS_RESOURCE_TYPES, "interest", "match")


def _quoted(values: Sequence[str]) -> str:
    """Render values as a SQL list: ``'a', 'b'``."""
    return ", ".join(f"'{value}'" for value in values)


def _replace_check(name: str, column: str, values: Sequence[str]) -> None:
    """Drop a closed-vocabulary check and create it again with a wider list.

    ``batch_alter_table`` is used because SQLite cannot alter a constraint in place; on
    PostgreSQL it emits the same ``ALTER TABLE ... DROP CONSTRAINT`` and ``ADD CONSTRAINT`` that
    the flow needs, so one code path serves both engines.
    """
    with op.batch_alter_table("audit_events") as batch:
        batch.drop_constraint(name, type_="check")
        batch.create_check_constraint(name, sa.text(f"{column} IN ({_quoted(values)})"))


def upgrade() -> None:
    """Allow the interest, match and contact actions and the two new resource types."""
    _replace_check("ck_audit_events_action", "action", ACTIONS)
    _replace_check("ck_audit_events_resource_type", "resource_type", RESOURCE_TYPES)


def downgrade() -> None:
    """Restore the previous closed vocabularies; fails if a row uses a new value."""
    _replace_check("ck_audit_events_action", "action", PREVIOUS_ACTIONS)
    _replace_check("ck_audit_events_resource_type", "resource_type", PREVIOUS_RESOURCE_TYPES)
