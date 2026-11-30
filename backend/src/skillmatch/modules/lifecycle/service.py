"""Administrative reads and the manual retry of deletion jobs.

These are monitoring and recovery tools, not the way deletions are processed: processing is the
job of :class:`skillmatch.modules.lifecycle.processor.DeletionProcessor`, run continuously by the
``skillmatch-lifecycle`` command.
"""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.core.errors import NotFoundError
from skillmatch.modules.audit import (
    AuditActor,
    AuditActorRole,
    AuditRecorder,
    DeletionKindRef,
    DeletionRetried,
)
from skillmatch.modules.lifecycle.errors import DeletionJobNotRetryableError
from skillmatch.modules.lifecycle.models import DeletionJob, DeletionJobTarget, JobState
from skillmatch.modules.lifecycle.schemas import (
    DeletionJobPage,
    DeletionJobRead,
    DeletionTargetRead,
    LifecycleSummary,
)

MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 50
_NOT_FOUND = "Recurso no encontrado."


class LifecycleAdminService:
    """Monitoring and recovery of the deletion queue, for administrators."""

    def __init__(self, session: AsyncSession) -> None:
        """Bind the service to the session of the current request."""
        self._session = session

    async def summary(self) -> LifecycleSummary:
        """Count jobs by state and report the ones that look stuck."""
        state_rows = await self._session.execute(
            select(DeletionJob.state, func.count()).group_by(DeletionJob.state)
        )
        counts = dict(state_rows.all())
        now = datetime.now(UTC)
        stuck = (
            await self._session.execute(
                select(func.count())
                .select_from(DeletionJob)
                .where(
                    DeletionJob.state == JobState.PROCESSING.value,
                    DeletionJob.locked_until < now,
                )
            )
        ).scalar_one()
        oldest = (
            await self._session.execute(
                select(func.min(DeletionJob.created_at)).where(
                    DeletionJob.state == JobState.PENDING.value
                )
            )
        ).scalar_one()
        return LifecycleSummary(
            pending=counts.get(JobState.PENDING.value, 0),
            processing=counts.get(JobState.PROCESSING.value, 0),
            completed=counts.get(JobState.COMPLETED.value, 0),
            dead=counts.get(JobState.DEAD.value, 0),
            stuck=stuck,
            oldest_pending_at=oldest,
        )

    async def list_jobs(
        self,
        *,
        state: JobState | None = None,
        before_id: int | None = None,
        limit: int = DEFAULT_PAGE_SIZE,
    ) -> DeletionJobPage:
        """Return one page of jobs, newest first, each with its destinations."""
        size = max(1, min(limit, MAX_PAGE_SIZE))
        statement = select(DeletionJob).order_by(DeletionJob.id.desc()).limit(size + 1)
        if state is not None:
            statement = statement.where(DeletionJob.state == state.value)
        if before_id is not None:
            statement = statement.where(DeletionJob.id < before_id)
        rows = list((await self._session.execute(statement)).scalars().all())
        page = rows[:size]
        next_cursor = page[-1].id if len(rows) > size and page else None

        targets_by_job: dict[int, list[DeletionTargetRead]] = {job.id: [] for job in page}
        if page:
            target_rows = (
                await self._session.execute(
                    select(DeletionJobTarget)
                    .where(DeletionJobTarget.job_id.in_(list(targets_by_job)))
                    .order_by(DeletionJobTarget.id)
                )
            ).scalars()
            for target in target_rows:
                targets_by_job[target.job_id].append(DeletionTargetRead.model_validate(target))
        items = [_to_read(job, targets_by_job[job.id]) for job in page]
        return DeletionJobPage(items=items, next_cursor=next_cursor)

    async def retry(self, admin_user_id: int, job_id: UUID) -> DeletionJobRead:
        """Put a dead job back in the queue; destinations that already confirmed are kept.

        Raises:
            NotFoundError: No job has this id.
            DeletionJobNotRetryableError: The job is not dead.
        """
        job = (
            await self._session.execute(select(DeletionJob).where(DeletionJob.job_id == job_id))
        ).scalar_one_or_none()
        if job is None:
            raise NotFoundError(_NOT_FOUND)
        if job.state != JobState.DEAD.value:
            raise DeletionJobNotRetryableError
        now = datetime.now(UTC)
        job.state = JobState.PENDING.value
        job.attempts = 0
        job.next_attempt_at = now
        job.locked_until = None
        job.updated_at = now
        AuditRecorder(self._session).record(
            DeletionRetried(kind=DeletionKindRef(job.kind)),
            actor=AuditActor(user_id=admin_user_id, role=AuditActorRole.ADMIN),
            resource_id=job.id,
        )
        await self._session.commit()
        target_rows = (
            await self._session.execute(
                select(DeletionJobTarget)
                .where(DeletionJobTarget.job_id == job.id)
                .order_by(DeletionJobTarget.id)
            )
        ).scalars()
        return _to_read(job, [DeletionTargetRead.model_validate(row) for row in target_rows])


def _to_read(job: DeletionJob, targets: list[DeletionTargetRead]) -> DeletionJobRead:
    """Build the response of a job without exposing the candidate it concerns."""
    return DeletionJobRead(
        job_id=job.job_id,
        kind=job.kind,
        scope=job.scope,
        state=job.state,
        attempts=job.attempts,
        max_attempts=job.max_attempts,
        next_attempt_at=job.next_attempt_at,
        locked_until=job.locked_until,
        last_failure=job.last_failure,
        created_at=job.created_at,
        completed_at=job.completed_at,
        targets=targets,
    )
