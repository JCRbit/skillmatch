"""Transactional outbox of deletions that cannot happen inside the request transaction (FR-019).

Deleting a profile or withdrawing a consent changes the application's own tables immediately, in
the request transaction. Derived copies (a search index, a vector store) live elsewhere and cannot
join that transaction, so the request also writes a *deletion job* in the same transaction. A
separate processor then makes every registered destination purge the data and confirm it.

A job row proves that a deletion was requested and how far it got; it does not prove that the data
is gone. Only a ``completed`` job does, and a job completes only when every registered destination
has verified the absence of the data (see :mod:`skillmatch.modules.lifecycle.processor`).
"""

import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from skillmatch.core.database import Base

DEFAULT_MAX_ATTEMPTS = 5


class JobKind(StrEnum):
    """Why the deletion was requested."""

    PROFILE_ERASURE = "profile_erasure"
    CONSENT_WITHDRAWAL = "consent_withdrawal"


class PurgeScope(StrEnum):
    """What a destination must stop holding."""

    ALL = "all"
    DISCOVERY = "discovery"
    LOCATION = "location"
    SKILLS = "skills"


class JobState(StrEnum):
    """Lifecycle of a job: ``pending -> processing -> completed`` (or ``dead``).

    A job turns ``dead`` after too many failed attempts.
    A failed attempt returns the job to ``pending`` with a later ``next_attempt_at``. A job stuck
    in ``processing`` past its lease is claimed again.
    """

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    DEAD = "dead"


class TargetState(StrEnum):
    """State of one destination within a job."""

    PENDING = "pending"
    CONFIRMED = "confirmed"


class FailureCode(StrEnum):
    """Why an attempt failed. A code, never an exception message (it could carry personal data)."""

    ADAPTER_ERROR = "adapter_error"
    VERIFICATION_FAILED = "verification_failed"
    UNEXPECTED = "unexpected"


def _quoted(values: type[StrEnum]) -> str:
    """Render the members of an enum as a SQL list: ``'a', 'b'``."""
    return ", ".join(f"'{member.value}'" for member in values)


def _utc_now() -> datetime:
    """Return the current time as a timezone-aware UTC datetime."""
    return datetime.now(UTC)


_ID_TYPE = BigInteger().with_variant(Integer(), "sqlite")
"""``BIGINT`` on PostgreSQL; SQLite only auto-increments a column declared ``INTEGER``."""


class DeletionJob(Base):
    """One requested deletion and its progress.

    ``candidate_id`` is a plain integer, not a foreign key: the profile it refers to is usually
    already gone when the job runs.
    """

    __tablename__ = "deletion_jobs"
    __table_args__ = (
        CheckConstraint(f"kind IN ({_quoted(JobKind)})", name="ck_deletion_jobs_kind"),
        CheckConstraint(f"scope IN ({_quoted(PurgeScope)})", name="ck_deletion_jobs_scope"),
        CheckConstraint(f"state IN ({_quoted(JobState)})", name="ck_deletion_jobs_state"),
        CheckConstraint(
            f"last_failure IS NULL OR last_failure IN ({_quoted(FailureCode)})",
            name="ck_deletion_jobs_last_failure",
        ),
        CheckConstraint("attempts >= 0", name="ck_deletion_jobs_attempts"),
        CheckConstraint("max_attempts >= 1", name="ck_deletion_jobs_max_attempts"),
        Index("ix_deletion_jobs_state_next_attempt_at", "state", "next_attempt_at"),
    )

    id: Mapped[int] = mapped_column(_ID_TYPE, primary_key=True, autoincrement=True)
    job_id: Mapped[uuid.UUID] = mapped_column(Uuid, unique=True, nullable=False, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    candidate_id: Mapped[int] = mapped_column(Integer, nullable=False)
    scope: Mapped[str] = mapped_column(String(10), nullable=False)
    state: Mapped[str] = mapped_column(String(12), nullable=False, default=JobState.PENDING.value)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=DEFAULT_MAX_ATTEMPTS)
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_failure: Mapped[str | None] = mapped_column(String(24), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DeletionJobTarget(Base):
    """Confirmation of one destination for one job.

    The job completes only when every registered destination has a ``confirmed`` row.
    """

    __tablename__ = "deletion_job_targets"
    __table_args__ = (
        UniqueConstraint("job_id", "target", name="uq_deletion_job_targets_job_id_target"),
        CheckConstraint(f"state IN ({_quoted(TargetState)})", name="ck_deletion_job_targets_state"),
        CheckConstraint(
            f"last_failure IS NULL OR last_failure IN ({_quoted(FailureCode)})",
            name="ck_deletion_job_targets_last_failure",
        ),
        CheckConstraint("attempts >= 0", name="ck_deletion_job_targets_attempts"),
    )

    id: Mapped[int] = mapped_column(_ID_TYPE, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("deletion_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target: Mapped[str] = mapped_column(String(40), nullable=False)
    state: Mapped[str] = mapped_column(
        String(10), nullable=False, default=TargetState.PENDING.value
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_failure: Mapped[str | None] = mapped_column(String(24), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
