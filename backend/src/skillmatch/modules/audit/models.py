"""Audit events: the persistent, append-only record of sensitive actions (FR-018).

Design rules, all enforced here or in the migration:

* **Closed vocabularies.** ``action``, ``outcome``, ``resource_type`` and ``actor_role`` are
  enums, mirrored by ``CHECK`` constraints, so a value that is not listed cannot be stored.
* **No identity.** There is no foreign key to ``users`` and no raw identifier: the actor and the
  resource are stored as opaque pseudonyms (``actor_ref``, ``resource_ref``). Deleting an account
  or a profile therefore never needs to touch the audit trail, and the trail alone does not
  reveal who someone is.
* **No free text.** ``details`` holds only values validated by a schema specific to each action
  (added with the recorder); nothing the client typed is ever copied into an event.
* **Append-only.** The application cannot update or delete an event (see the guards at the end of
  this file). PostgreSQL enforces the same rule with triggers created by the migration.
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    Delete,
    Integer,
    String,
    Update,
    Uuid,
    event,
)
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Mapped, Mapper, ORMExecuteState, Session, mapped_column

from skillmatch.core.database import Base
from skillmatch.modules.audit.errors import AuditImmutableError

CURRENT_SCHEMA_VERSION = 1
"""Version of the ``details`` schemas written today."""


class AuditAction(StrEnum):
    """Every sensitive action that produces an audit event."""

    AUTH_REGISTERED = "auth.registered"
    AUTH_LOGIN = "auth.login"
    AUTH_LOGIN_FAILED = "auth.login_failed"
    PROFILE_CREATED = "profile.created"
    PROFILE_DELETED = "profile.deleted"
    VISIBILITY_CHANGED = "visibility.changed"
    CONSENT_GRANTED = "consent.granted"
    CONSENT_WITHDRAWN = "consent.withdrawn"
    PROJECT_DELETED = "project.deleted"
    EVIDENCE_REVIEWED = "evidence.reviewed"
    PROJECTION_VIEWED = "projection.viewed"
    COMPANY_CREATED = "company.created"
    COMPANY_UPDATED = "company.updated"
    COMPANY_DELETED = "company.deleted"
    VACANCY_CREATED = "vacancy.created"
    VACANCY_UPDATED = "vacancy.updated"
    VACANCY_DELETED = "vacancy.deleted"
    AUDIT_READ = "audit.read"
    DELETION_COMPLETED = "deletion.completed"
    DELETION_FAILED = "deletion.failed"
    DELETION_RETRIED = "deletion.retried"
    # Appended at the end, like the migration does: the vocabulary is a closed list and its order
    # is part of the frozen contract, so new values never go in the middle.
    INTEREST_EXPRESSED = "interest.expressed"
    INTEREST_WITHDRAWN = "interest.withdrawn"
    MATCH_CREATED = "match.created"
    MATCH_CLOSED = "match.closed"
    CONTACT_RELEASED = "contact.released"


class AuditOutcome(StrEnum):
    """How the audited operation ended."""

    SUCCESS = "success"
    DENIED = "denied"
    FAILED = "failed"


class AuditResourceType(StrEnum):
    """Kind of resource an action acted on."""

    USER = "user"
    CANDIDATE_PROFILE = "candidate_profile"
    PROJECT = "project"
    EVIDENCE = "evidence"
    COMPANY = "company"
    VACANCY = "vacancy"
    AUDIT_LOG = "audit_log"
    DELETION_JOB = "deletion_job"
    INTEREST = "interest"
    MATCH = "match"


class AuditActorRole(StrEnum):
    """Role of the actor. ``SYSTEM`` is the background processing of deletions.

    Defined here instead of reusing the identity roles so the audit module depends on no other
    module.
    """

    TALENTO = "talento"
    EMPRESA = "empresa"
    ADMIN = "admin"
    SYSTEM = "system"


def _quoted(values: type[StrEnum]) -> str:
    """Render the members of an enum as a SQL list: ``'a', 'b'``."""
    return ", ".join(f"'{member.value}'" for member in values)


_ID_TYPE = BigInteger().with_variant(Integer(), "sqlite")
"""``BIGINT`` on PostgreSQL; SQLite only auto-increments a column declared ``INTEGER``."""


class AuditEvent(Base):
    """One audited action. Rows are only ever inserted."""

    __tablename__ = "audit_events"
    __table_args__ = (
        CheckConstraint(f"action IN ({_quoted(AuditAction)})", name="ck_audit_events_action"),
        CheckConstraint(f"outcome IN ({_quoted(AuditOutcome)})", name="ck_audit_events_outcome"),
        CheckConstraint(
            f"resource_type IN ({_quoted(AuditResourceType)})",
            name="ck_audit_events_resource_type",
        ),
        CheckConstraint(
            f"actor_role IS NULL OR actor_role IN ({_quoted(AuditActorRole)})",
            name="ck_audit_events_actor_role",
        ),
        CheckConstraint("schema_version >= 1", name="ck_audit_events_schema_version"),
    )

    id: Mapped[int] = mapped_column(_ID_TYPE, primary_key=True, autoincrement=True)
    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, unique=True, nullable=False, default=uuid.uuid4
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC), index=True
    )
    action: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    outcome: Mapped[str] = mapped_column(String(10), nullable=False)
    actor_ref: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    actor_role: Mapped[str | None] = mapped_column(String(10), nullable=True)
    resource_type: Mapped[str] = mapped_column(String(20), nullable=False)
    resource_ref: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    schema_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=CURRENT_SCHEMA_VERSION
    )
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


_IMMUTABLE_MESSAGE = "Audit events are append-only: they cannot be changed or deleted."


@event.listens_for(AuditEvent, "before_update")
def _reject_update(
    _mapper: Mapper[AuditEvent], _connection: Connection, _target: AuditEvent
) -> None:
    """Refuse to flush a change to an audit event loaded through the ORM."""
    raise AuditImmutableError(_IMMUTABLE_MESSAGE)


@event.listens_for(AuditEvent, "before_delete")
def _reject_delete(
    _mapper: Mapper[AuditEvent], _connection: Connection, _target: AuditEvent
) -> None:
    """Refuse to flush the deletion of an audit event loaded through the ORM."""
    raise AuditImmutableError(_IMMUTABLE_MESSAGE)


@event.listens_for(Session, "do_orm_execute")
def _reject_bulk_changes(orm_execute_state: ORMExecuteState) -> None:
    """Refuse ``UPDATE``/``DELETE`` statements aimed at the audit table.

    Covers ORM-enabled statements (``update(AuditEvent)``) and statements written against the
    table itself. Statements run directly on a connection bypass the session and are stopped only
    by the PostgreSQL triggers.
    """
    statement = orm_execute_state.statement
    targets_audit_table = (
        isinstance(statement, Update | Delete)
        and getattr(statement.table, "name", None) == AuditEvent.__tablename__
    )
    if targets_audit_table:
        raise AuditImmutableError(_IMMUTABLE_MESSAGE)
