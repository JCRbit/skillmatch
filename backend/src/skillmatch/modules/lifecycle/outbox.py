"""Staging of deletion jobs inside the transaction of the request that asks for them."""

from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.lifecycle.models import (
    DEFAULT_MAX_ATTEMPTS,
    DeletionJob,
    JobKind,
    JobState,
    PurgeScope,
)


class LifecycleOutbox:
    """Writes deletion jobs; like the audit recorder, it never commits.

    The service that performs the deletion calls :meth:`enqueue` before its own ``commit()``: the
    request, the local deletion and the job are one transaction. If the transaction rolls back,
    no job exists; if it commits, the job is durable and the processor will find it.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Bind the outbox to the session of the current request."""
        self._session = session

    def enqueue(self, kind: JobKind, candidate_id: int, scope: PurgeScope) -> DeletionJob:
        """Stage a pending job, runnable immediately, and return it."""
        job = DeletionJob(
            kind=kind.value,
            candidate_id=candidate_id,
            scope=scope.value,
            state=JobState.PENDING.value,
            attempts=0,
            max_attempts=DEFAULT_MAX_ATTEMPTS,
        )
        self._session.add(job)
        return job
