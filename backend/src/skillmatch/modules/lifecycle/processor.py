"""Processing of deletion jobs: claim, purge, verify, confirm, retry.

Guarantees, and how each one is obtained:

* **No double processing, no lost job.** A job is claimed with a compare-and-set ``UPDATE`` that
  only succeeds while the job is ``pending`` and due, or ``processing`` with an expired lease.
  Two workers cannot both win it, and a worker that crashed mid-job loses its lease so the job is
  claimed again. The claim works the same on PostgreSQL and SQLite.
* **Idempotency.** Destinations purge and verify idempotently, and a destination that already
  confirmed a job is skipped when the job is retried.
* **Nothing is "done" until every destination says so.** A job is ``completed`` only when every
  registered destination has a ``confirmed`` row. Any failure, whether an exception or a failed
  verification, leaves the job ``pending`` with a later ``next_attempt_at`` (exponential
  back-off) until ``max_attempts``, after which it is ``dead`` and waits for an administrator.
* **No empty confirmations.** A processor without destinations refuses to be built: an empty
  registry would otherwise "complete" every job without checking anything.

The processor owns its transactions (it commits), unlike the audit recorder and the outbox.
Destination calls may do slow I/O, so each claim and each job runs in its own session.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final, cast
from uuid import UUID

from sqlalchemy import and_, or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from skillmatch.core.logging import get_logger
from skillmatch.modules.audit import (
    SYSTEM_ACTOR,
    AuditOutcome,
    AuditRecorder,
    DeletionCompleted,
    DeletionFailed,
    DeletionFailureRef,
    DeletionKindRef,
)
from skillmatch.modules.lifecycle.errors import LifecycleConfigurationError
from skillmatch.modules.lifecycle.models import (
    DeletionJob,
    DeletionJobTarget,
    FailureCode,
    JobKind,
    JobState,
    PurgeScope,
    TargetState,
)
from skillmatch.modules.lifecycle.ports import DerivedIndexPort, PurgeRequest, Verification

logger = get_logger(__name__)

DEFAULT_LEASE: Final = timedelta(minutes=5)
"""How long a claimed job is reserved. Longer than the slowest expected destination call."""

_CLAIM_ATTEMPTS: Final = 3
"""How many times to look for a job when other workers keep winning the claim."""


def _utc_now() -> datetime:
    """Return the current time as a timezone-aware UTC datetime."""
    return datetime.now(UTC)


def default_backoff(attempts: int) -> timedelta:
    """Wait before the next attempt: 30 s, 60 s, 120 s ... capped at one hour."""
    return timedelta(seconds=min(30 * 2 ** max(attempts - 1, 0), 3600))


@dataclass(frozen=True, slots=True)
class RunSummary:
    """What one pass of the processor did."""

    claimed: int = 0
    completed: int = 0
    retried: int = 0
    dead: int = 0


class DeletionProcessor:
    """Runs pending deletion jobs against the registered destinations."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        adapters: Sequence[DerivedIndexPort],
        *,
        clock: Callable[[], datetime] = _utc_now,
        lease: timedelta = DEFAULT_LEASE,
        backoff: Callable[[int], timedelta] = default_backoff,
    ) -> None:
        """Create the processor.

        Raises:
            LifecycleConfigurationError: No destinations, or two with the same name.
        """
        if not adapters:
            msg = "The deletion processor needs at least one destination to confirm against."
            raise LifecycleConfigurationError(msg)
        names = [adapter.name for adapter in adapters]
        if len(set(names)) != len(names):
            msg = "Deletion destinations must have unique names."
            raise LifecycleConfigurationError(msg)
        self._session_factory = session_factory
        self._adapters = tuple(adapters)
        self._clock = clock
        self._lease = lease
        self._backoff = backoff

    async def run_once(self, limit: int = 20) -> RunSummary:
        """Process up to ``limit`` due jobs and report what happened."""
        claimed = completed = retried = dead = 0
        for _ in range(limit):
            job_pk = await self._claim_next()
            if job_pk is None:
                break
            claimed += 1
            state = await self._process(job_pk)
            if state is JobState.COMPLETED:
                completed += 1
            elif state is JobState.DEAD:
                dead += 1
            else:
                retried += 1
        return RunSummary(claimed=claimed, completed=completed, retried=retried, dead=dead)

    async def _claim_next(self) -> int | None:
        """Reserve the oldest due job, or return ``None`` when there is none."""
        now = self._clock()
        runnable = or_(
            and_(
                DeletionJob.state == JobState.PENDING.value,
                DeletionJob.next_attempt_at <= now,
            ),
            and_(
                DeletionJob.state == JobState.PROCESSING.value,
                DeletionJob.locked_until < now,
            ),
        )
        for _ in range(_CLAIM_ATTEMPTS):
            async with self._session_factory() as session:
                job_pk = (
                    await session.execute(
                        select(DeletionJob.id)
                        .where(runnable)
                        .order_by(DeletionJob.next_attempt_at, DeletionJob.id)
                        .limit(1)
                    )
                ).scalar_one_or_none()
                if job_pk is None:
                    return None
                result = await session.execute(
                    update(DeletionJob)
                    .where(DeletionJob.id == job_pk, runnable)
                    .values(
                        state=JobState.PROCESSING.value,
                        locked_until=now + self._lease,
                        attempts=DeletionJob.attempts + 1,
                        updated_at=now,
                    )
                )
                await session.commit()
                if cast("CursorResult[Any]", result).rowcount == 1:
                    return job_pk
        return None

    async def _process(self, job_pk: int) -> JobState:
        """Run one claimed job against every destination and settle its state.

        The transaction that reads the job is closed before any destination is called, so no
        database connection is held during slow external I/O, and the job and its confirmation
        rows are read again afterwards: the outcome never depends on stale in-memory state.
        """
        async with self._session_factory() as session:
            job = await session.get(DeletionJob, job_pk)
            if job is None:  # pragma: no cover - jobs are never deleted by the application
                msg = f"Deletion job {job_pk} disappeared after being claimed."
                raise LifecycleConfigurationError(msg)
            if job.attempts > job.max_attempts:
                # Claimed again and again without ever finishing (for example a crash loop).
                return await self._settle_dead(session, job, FailureCode.UNEXPECTED)

            request = PurgeRequest(
                candidate_id=job.candidate_id,
                scope=PurgeScope(job.scope),
                kind=JobKind(job.kind),
            )
            job_uuid = job.job_id
            targets = await self._load_targets(session, job)
            await session.commit()  # persist the confirmation rows and release the connection

            failures: dict[str, FailureCode] = {}
            for adapter in self._adapters:
                if targets[adapter.name].state == TargetState.CONFIRMED.value:
                    continue
                outcome = await self._run_adapter(adapter, request, job_uuid)
                if outcome is not None:
                    failures[adapter.name] = outcome

            job = await session.get(DeletionJob, job_pk, populate_existing=True)
            if job is None:  # pragma: no cover - jobs are never deleted by the application
                msg = f"Deletion job {job_pk} disappeared while it was processed."
                raise LifecycleConfigurationError(msg)
            targets = await self._load_targets(session, job)
            now = self._clock()
            for adapter in self._adapters:
                target = targets[adapter.name]
                if target.state == TargetState.CONFIRMED.value:
                    continue
                target.attempts += 1
                failure = failures.get(adapter.name)
                if failure is None:
                    target.state = TargetState.CONFIRMED.value
                    target.confirmed_at = now
                    target.last_failure = None
                else:
                    target.last_failure = failure.value

            confirmed = sum(
                1
                for adapter in self._adapters
                if targets[adapter.name].state == TargetState.CONFIRMED.value
            )
            if confirmed == len(self._adapters):
                return await self._settle_completed(session, job, confirmed)
            first_failure = next(iter(failures.values()), FailureCode.UNEXPECTED)
            if job.attempts >= job.max_attempts:
                return await self._settle_dead(session, job, first_failure)
            return await self._settle_retry(session, job, first_failure)

    async def _load_targets(
        self, session: AsyncSession, job: DeletionJob
    ) -> dict[str, DeletionJobTarget]:
        """Return one confirmation row per registered destination, creating the missing ones."""
        rows = (
            await session.execute(
                select(DeletionJobTarget).where(DeletionJobTarget.job_id == job.id)
            )
        ).scalars()
        targets = {row.target: row for row in rows}
        for adapter in self._adapters:
            if adapter.name not in targets:
                target = DeletionJobTarget(
                    job_id=job.id,
                    target=adapter.name,
                    state=TargetState.PENDING.value,
                    attempts=0,
                )
                session.add(target)
                targets[adapter.name] = target
        return targets

    async def _run_adapter(
        self, adapter: DerivedIndexPort, request: PurgeRequest, job_uuid: UUID
    ) -> FailureCode | None:
        """Purge then verify one destination; return the failure, or ``None`` if confirmed.

        Only the exception *type* is logged: its message could contain personal data.
        """
        try:
            await adapter.purge(request)
            verification = await adapter.verify(request)
        except Exception as exc:
            logger.warning(
                "Deletion destination %s failed for job %s (%s).",
                adapter.name,
                job_uuid,
                type(exc).__name__,
            )
            return FailureCode.ADAPTER_ERROR
        if verification is Verification.STILL_PRESENT:
            logger.warning(
                "Deletion destination %s still holds data for job %s.", adapter.name, job_uuid
            )
            return FailureCode.VERIFICATION_FAILED
        return None

    async def _settle_completed(
        self, session: AsyncSession, job: DeletionJob, confirmed: int
    ) -> JobState:
        """Mark the job completed and audit it, in one transaction."""
        now = self._clock()
        job.state = JobState.COMPLETED.value
        job.completed_at = now
        job.locked_until = None
        job.last_failure = None
        job.updated_at = now
        AuditRecorder(session).record(
            DeletionCompleted(
                kind=DeletionKindRef(job.kind),
                targets_confirmed=confirmed,
            ),
            actor=SYSTEM_ACTOR,
            resource_id=job.id,
        )
        await session.commit()
        return JobState.COMPLETED

    async def _settle_retry(
        self, session: AsyncSession, job: DeletionJob, failure: FailureCode
    ) -> JobState:
        """Return the job to the queue with back-off."""
        now = self._clock()
        job.state = JobState.PENDING.value
        job.next_attempt_at = now + self._backoff(job.attempts)
        job.locked_until = None
        job.last_failure = failure.value
        job.updated_at = now
        await session.commit()
        return JobState.PENDING

    async def _settle_dead(
        self, session: AsyncSession, job: DeletionJob, failure: FailureCode
    ) -> JobState:
        """Give up on the job, audit the failure and leave it for an administrator."""
        now = self._clock()
        job.state = JobState.DEAD.value
        job.locked_until = None
        job.last_failure = failure.value
        job.updated_at = now
        AuditRecorder(session).record(
            DeletionFailed(
                kind=DeletionKindRef(job.kind),
                failure=DeletionFailureRef(failure.value),
            ),
            actor=SYSTEM_ACTOR,
            resource_id=job.id,
            outcome=AuditOutcome.FAILED,
        )
        await session.commit()
        return JobState.DEAD
