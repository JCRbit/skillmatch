"""add append-only audit events table.

Revision ID: d4e5f6a7b8c9
Revises: b2c3d4e5f6a7
Create Date: 2026-11-28 18:00:00.000000

The value lists below are a frozen copy of the vocabularies at the time of this revision, on
purpose: a migration must keep describing the schema it created even when the application enums
change later. A test checks that the copy and the model agree.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d4e5f6a7b8c9"
down_revision: str | Sequence[str] | None = "b2c3d4e5f6a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AUDIT_ACTIONS: tuple[str, ...] = (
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
AUDIT_OUTCOMES: tuple[str, ...] = ("success", "denied", "failed")
AUDIT_RESOURCE_TYPES: tuple[str, ...] = (
    "user",
    "candidate_profile",
    "project",
    "evidence",
    "company",
    "vacancy",
    "audit_log",
    "deletion_job",
)
AUDIT_ACTOR_ROLES: tuple[str, ...] = ("talento", "empresa", "admin", "system")

_REJECT_FUNCTION = "audit_events_reject_change"
_ROW_TRIGGER = "audit_events_no_update_delete"
_TRUNCATE_TRIGGER = "audit_events_no_truncate"


def _quoted(values: Sequence[str]) -> str:
    """Render values as a SQL list: ``'a', 'b'``."""
    return ", ".join(f"'{value}'" for value in values)


def _is_postgresql() -> bool:
    """Whether the migration runs on PostgreSQL, where the append-only triggers exist."""
    return op.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    """Create ``audit_events`` and, on PostgreSQL, the triggers that make it append-only."""
    op.create_table(
        "audit_events",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("outcome", sa.String(length=10), nullable=False),
        sa.Column("actor_ref", sa.String(length=64), nullable=True),
        sa.Column("actor_role", sa.String(length=10), nullable=True),
        sa.Column("resource_type", sa.String(length=20), nullable=False),
        sa.Column("resource_ref", sa.String(length=64), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.CheckConstraint(f"action IN ({_quoted(AUDIT_ACTIONS)})", name="ck_audit_events_action"),
        sa.CheckConstraint(
            f"outcome IN ({_quoted(AUDIT_OUTCOMES)})", name="ck_audit_events_outcome"
        ),
        sa.CheckConstraint(
            f"resource_type IN ({_quoted(AUDIT_RESOURCE_TYPES)})",
            name="ck_audit_events_resource_type",
        ),
        sa.CheckConstraint(
            f"actor_role IS NULL OR actor_role IN ({_quoted(AUDIT_ACTOR_ROLES)})",
            name="ck_audit_events_actor_role",
        ),
        sa.CheckConstraint("schema_version >= 1", name="ck_audit_events_schema_version"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index(op.f("ix_audit_events_action"), "audit_events", ["action"], unique=False)
    op.create_index(op.f("ix_audit_events_actor_ref"), "audit_events", ["actor_ref"], unique=False)
    op.create_index(
        op.f("ix_audit_events_occurred_at"), "audit_events", ["occurred_at"], unique=False
    )
    op.create_index(
        op.f("ix_audit_events_resource_ref"), "audit_events", ["resource_ref"], unique=False
    )

    if _is_postgresql():
        # Keep ``:`` and ``%`` out of these statements: they would be read as parameters.
        op.execute(
            f"""
            CREATE FUNCTION {_REJECT_FUNCTION}() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'audit_events is append-only'
                    USING ERRCODE = 'restrict_violation';
            END;
            $$ LANGUAGE plpgsql
            """
        )
        op.execute(
            f"CREATE TRIGGER {_ROW_TRIGGER} BEFORE UPDATE OR DELETE ON audit_events "
            f"FOR EACH ROW EXECUTE FUNCTION {_REJECT_FUNCTION}()"
        )
        op.execute(
            f"CREATE TRIGGER {_TRUNCATE_TRIGGER} BEFORE TRUNCATE ON audit_events "
            f"FOR EACH STATEMENT EXECUTE FUNCTION {_REJECT_FUNCTION}()"
        )


def downgrade() -> None:
    """Drop the audit table together with its triggers and function."""
    if _is_postgresql():
        op.execute(f"DROP TRIGGER IF EXISTS {_TRUNCATE_TRIGGER} ON audit_events")
        op.execute(f"DROP TRIGGER IF EXISTS {_ROW_TRIGGER} ON audit_events")
    op.drop_index(op.f("ix_audit_events_resource_ref"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_occurred_at"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_actor_ref"), table_name="audit_events")
    op.drop_index(op.f("ix_audit_events_action"), table_name="audit_events")
    op.drop_table("audit_events")
    if _is_postgresql():
        op.execute(f"DROP FUNCTION IF EXISTS {_REJECT_FUNCTION}()")
