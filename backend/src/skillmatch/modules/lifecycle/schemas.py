"""Response schemas of the lifecycle administration API.

Deliberately without ``candidate_id``: administrators monitor the queue, they do not need to know
whose data a job concerns, and the audit trail already carries pseudonymous references.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DeletionTargetRead(BaseModel):
    """Confirmation of one destination."""

    model_config = ConfigDict(from_attributes=True)

    target: str
    state: str
    attempts: int
    last_failure: str | None
    confirmed_at: datetime | None


class DeletionJobRead(BaseModel):
    """One deletion job and the state of each destination."""

    job_id: UUID
    kind: str
    scope: str
    state: str
    attempts: int
    max_attempts: int
    next_attempt_at: datetime
    locked_until: datetime | None
    last_failure: str | None
    created_at: datetime
    completed_at: datetime | None
    targets: list[DeletionTargetRead]


class DeletionJobPage(BaseModel):
    """A page of jobs, newest first."""

    items: list[DeletionJobRead]
    next_cursor: int | None


class LifecycleSummary(BaseModel):
    """Health of the queue at a glance.

    ``stuck`` counts jobs whose lease expired while ``processing``: they are recovered by the
    next pass of the processor, but a number that stays above zero means no processor is running.
    ``dead`` jobs need an administrator.
    """

    pending: int
    processing: int
    completed: int
    dead: int
    stuck: int
    oldest_pending_at: datetime | None
