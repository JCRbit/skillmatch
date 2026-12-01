"""The deletion processor: claims, confirmation per destination, retries, recovery, dead jobs.

Every test runs against a real (in-memory) database: the guarantees under test are about what is
persisted, so mocks would prove nothing. Destinations are fakes with scripted behaviour, because
their *contract* (purge, verify, idempotence) is what the processor depends on.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import cast

import pytest
from sqlalchemy import Table, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from skillmatch.modules.audit import AuditAction, AuditEvent
from skillmatch.modules.lifecycle import (
    DeletionJob,
    DeletionJobTarget,
    DeletionProcessor,
    JobKind,
    JobState,
    LifecycleConfigurationError,
    LifecycleOutbox,
    PurgeRequest,
    PurgeScope,
    TargetState,
    Verification,
    default_backoff,
)

T0 = datetime.now(UTC) + timedelta(hours=1)
"""The clock of the tests starts after any job is created, so new jobs are due immediately."""
Factory = async_sessionmaker[AsyncSession]


class Clock:
    """A clock the test moves by hand."""

    def __init__(self) -> None:
        self.now = T0

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


@dataclass
class FakeDestination:
    """A destination whose answers are scripted and whose calls are recorded."""

    name: str = "fake"
    purge_errors: int = 0
    verifications: list[Verification] = field(default_factory=list)
    purged: list[PurgeRequest] = field(default_factory=list)
    verified: list[PurgeRequest] = field(default_factory=list)

    async def purge(self, request: PurgeRequest) -> None:
        self.purged.append(request)
        if self.purge_errors > 0:
            self.purge_errors -= 1
            msg = "ana.garcia@example.com is still indexed"  # personal data in an error message
            raise RuntimeError(msg)

    async def verify(self, request: PurgeRequest) -> Verification:
        self.verified.append(request)
        if self.verifications:
            return self.verifications.pop(0)
        return Verification.ABSENT


def _run[R](scenario: Callable[[Factory], Awaitable[R]]) -> R:
    async def _main() -> R:
        engine = create_async_engine(
            "sqlite+aiosqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        try:
            async with engine.begin() as connection:
                for model in (DeletionJob, DeletionJobTarget, AuditEvent):
                    await connection.run_sync(cast(Table, model.__table__).create)
            return await scenario(async_sessionmaker(engine, expire_on_commit=False))
        finally:
            await engine.dispose()

    return asyncio.run(_main())


async def _enqueue(
    factory: Factory,
    *,
    kind: JobKind = JobKind.PROFILE_ERASURE,
    scope: PurgeScope = PurgeScope.ALL,
    candidate_id: int = 42,
    max_attempts: int | None = None,
) -> int:
    async with factory() as session:
        job = LifecycleOutbox(session).enqueue(kind, candidate_id, scope)
        if max_attempts is not None:
            job.max_attempts = max_attempts
        await session.commit()
        return job.id


async def _job(factory: Factory, job_pk: int) -> DeletionJob:
    async with factory() as session:
        result = await session.execute(select(DeletionJob).where(DeletionJob.id == job_pk))
        return result.scalar_one()


async def _targets(factory: Factory, job_pk: int) -> dict[str, DeletionJobTarget]:
    async with factory() as session:
        result = await session.execute(
            select(DeletionJobTarget).where(DeletionJobTarget.job_id == job_pk)
        )
        return {row.target: row for row in result.scalars()}


async def _audit_actions(factory: Factory) -> list[str]:
    async with factory() as session:
        rows = (await session.execute(select(AuditEvent).order_by(AuditEvent.id))).scalars()
        return [row.action for row in rows]


# --------------------------------------------------------------------------- set-up
def test_a_processor_without_destinations_refuses_to_exist() -> None:
    """An empty registry would 'complete' every job without checking anything."""

    async def scenario(factory: Factory) -> None:
        with pytest.raises(LifecycleConfigurationError):
            DeletionProcessor(factory, [])

    _run(scenario)


def test_destinations_must_have_unique_names() -> None:
    async def scenario(factory: Factory) -> None:
        with pytest.raises(LifecycleConfigurationError):
            DeletionProcessor(factory, [FakeDestination("a"), FakeDestination("a")])

    _run(scenario)


def test_back_off_grows_and_is_capped() -> None:
    assert default_backoff(1) == timedelta(seconds=30)
    assert default_backoff(2) == timedelta(seconds=60)
    assert default_backoff(3) == timedelta(seconds=120)
    assert default_backoff(50) == timedelta(hours=1)


# --------------------------------------------------------------------------- outbox
def test_the_job_is_only_durable_when_the_callers_transaction_commits() -> None:
    async def scenario(factory: Factory) -> tuple[int, int]:
        async with factory() as session:
            LifecycleOutbox(session).enqueue(JobKind.PROFILE_ERASURE, 1, PurgeScope.ALL)
            await session.rollback()
        rolled_back = len(await _all_jobs(factory))
        await _enqueue(factory)
        return rolled_back, len(await _all_jobs(factory))

    assert _run(scenario) == (0, 1)


async def _all_jobs(factory: Factory) -> list[DeletionJob]:
    async with factory() as session:
        return list((await session.execute(select(DeletionJob))).scalars())


# --------------------------------------------------------------------------- happy path
def test_a_job_completes_only_after_the_destination_verifies_absence() -> None:
    destination = FakeDestination()

    async def scenario(factory: Factory) -> tuple[DeletionJob, dict[str, DeletionJobTarget]]:
        job_pk = await _enqueue(factory)
        summary = await DeletionProcessor(factory, [destination], clock=Clock()).run_once()
        assert (summary.claimed, summary.completed) == (1, 1)
        return await _job(factory, job_pk), await _targets(factory, job_pk)

    job, targets = _run(scenario)

    assert job.state == JobState.COMPLETED.value
    assert job.completed_at is not None
    assert job.locked_until is None
    assert targets["fake"].state == TargetState.CONFIRMED.value
    assert len(destination.purged) == 1
    assert len(destination.verified) == 1


def test_completion_is_audited_in_the_same_transaction() -> None:
    async def scenario(factory: Factory) -> list[str]:
        await _enqueue(factory)
        await DeletionProcessor(factory, [FakeDestination()], clock=Clock()).run_once()
        return await _audit_actions(factory)

    assert _run(scenario) == [AuditAction.DELETION_COMPLETED.value]


def test_a_superseded_request_counts_as_confirmed() -> None:
    async def scenario(factory: Factory) -> str:
        job_pk = await _enqueue(factory, kind=JobKind.CONSENT_WITHDRAWAL, scope=PurgeScope.SKILLS)
        destination = FakeDestination(verifications=[Verification.SUPERSEDED])
        await DeletionProcessor(factory, [destination], clock=Clock()).run_once()
        return (await _job(factory, job_pk)).state

    assert _run(scenario) == JobState.COMPLETED.value


def test_an_empty_queue_does_nothing() -> None:
    async def scenario(factory: Factory) -> int:
        return (await DeletionProcessor(factory, [FakeDestination()]).run_once()).claimed

    assert _run(scenario) == 0


# --------------------------------------------------------------------------- failures and retries
def test_a_failing_destination_keeps_the_job_pending_with_back_off() -> None:
    destination = FakeDestination(purge_errors=1)
    clock = Clock()

    async def scenario(factory: Factory) -> tuple[DeletionJob, dict[str, DeletionJobTarget]]:
        job_pk = await _enqueue(factory)
        summary = await DeletionProcessor(factory, [destination], clock=clock).run_once()
        assert (summary.retried, summary.completed) == (1, 0)
        return await _job(factory, job_pk), await _targets(factory, job_pk)

    job, targets = _run(scenario)

    assert job.state == JobState.PENDING.value
    assert job.attempts == 1
    assert job.last_failure == "adapter_error"
    assert job.next_attempt_at.replace(tzinfo=UTC) == T0 + default_backoff(1)
    assert job.completed_at is None
    assert targets["fake"].state == TargetState.PENDING.value
    assert targets["fake"].last_failure == "adapter_error"


def test_a_job_that_is_not_due_yet_is_left_alone_and_then_retried() -> None:
    destination = FakeDestination(purge_errors=1)
    clock = Clock()

    async def scenario(factory: Factory) -> tuple[int, str]:
        job_pk = await _enqueue(factory)
        processor = DeletionProcessor(factory, [destination], clock=clock)
        await processor.run_once()
        not_due = (await processor.run_once()).claimed
        clock.advance(default_backoff(1) + timedelta(seconds=1))
        await processor.run_once()
        return not_due, (await _job(factory, job_pk)).state

    assert _run(scenario) == (0, JobState.COMPLETED.value)


def test_a_failed_verification_is_a_failure_even_when_purge_raised_nothing() -> None:
    destination = FakeDestination(verifications=[Verification.STILL_PRESENT])

    async def scenario(factory: Factory) -> DeletionJob:
        job_pk = await _enqueue(factory)
        await DeletionProcessor(factory, [destination], clock=Clock()).run_once()
        return await _job(factory, job_pk)

    job = _run(scenario)

    assert job.state == JobState.PENDING.value
    assert job.last_failure == "verification_failed"
    assert job.completed_at is None


def test_the_error_message_of_a_destination_never_reaches_the_database() -> None:
    destination = FakeDestination(purge_errors=1)

    async def scenario(factory: Factory) -> str:
        job_pk = await _enqueue(factory)
        await DeletionProcessor(factory, [destination], clock=Clock()).run_once()
        job, targets = await _job(factory, job_pk), await _targets(factory, job_pk)
        return f"{job.last_failure} {targets['fake'].last_failure}"

    assert "ana.garcia" not in _run(scenario)


def test_a_destination_that_confirmed_is_not_asked_again_when_another_one_fails() -> None:
    good = FakeDestination("good")
    flaky = FakeDestination("flaky", purge_errors=1)
    clock = Clock()

    async def scenario(factory: Factory) -> tuple[str, dict[str, DeletionJobTarget]]:
        job_pk = await _enqueue(factory)
        processor = DeletionProcessor(factory, [good, flaky], clock=clock)
        await processor.run_once()
        assert (await _job(factory, job_pk)).state == JobState.PENDING.value
        clock.advance(timedelta(hours=1))
        await processor.run_once()
        return (await _job(factory, job_pk)).state, await _targets(factory, job_pk)

    state, targets = _run(scenario)

    assert state == JobState.COMPLETED.value
    assert len(good.purged) == 1  # idempotent: confirmed once, never repeated
    assert len(flaky.purged) == 2
    assert {target.state for target in targets.values()} == {TargetState.CONFIRMED.value}


def test_a_job_with_one_unconfirmed_destination_is_never_completed() -> None:
    good = FakeDestination("good")
    stubborn = FakeDestination("stubborn", verifications=[Verification.STILL_PRESENT] * 10)

    async def scenario(factory: Factory) -> DeletionJob:
        job_pk = await _enqueue(factory)
        await DeletionProcessor(factory, [good, stubborn], clock=Clock()).run_once()
        return await _job(factory, job_pk)

    assert _run(scenario).state != JobState.COMPLETED.value


# --------------------------------------------------------------------------- dead jobs
def test_a_job_out_of_attempts_is_dead_audited_and_never_completed() -> None:
    destination = FakeDestination(purge_errors=99)
    clock = Clock()

    async def scenario(factory: Factory) -> tuple[DeletionJob, list[str]]:
        job_pk = await _enqueue(factory, max_attempts=2)
        processor = DeletionProcessor(factory, [destination], clock=clock)
        await processor.run_once()
        clock.advance(timedelta(hours=1))
        summary = await processor.run_once()
        assert summary.dead == 1
        return await _job(factory, job_pk), await _audit_actions(factory)

    job, actions = _run(scenario)

    assert job.state == JobState.DEAD.value
    assert job.completed_at is None
    assert job.attempts == 2
    assert actions == [AuditAction.DELETION_FAILED.value]


def test_a_dead_job_is_not_picked_up_again() -> None:
    destination = FakeDestination(purge_errors=99)
    clock = Clock()

    async def scenario(factory: Factory) -> int:
        await _enqueue(factory, max_attempts=1)
        processor = DeletionProcessor(factory, [destination], clock=clock)
        await processor.run_once()
        clock.advance(timedelta(days=1))
        return (await processor.run_once()).claimed

    assert _run(scenario) == 0


# --------------------------------------------------------------------------- claims and recovery
def test_two_workers_cannot_claim_the_same_job() -> None:
    clock = Clock()

    async def scenario(factory: Factory) -> tuple[int | None, int | None]:
        await _enqueue(factory)
        first = DeletionProcessor(factory, [FakeDestination()], clock=clock)
        second = DeletionProcessor(factory, [FakeDestination()], clock=clock)
        return await first._claim_next(), await second._claim_next()

    first, second = _run(scenario)

    assert first is not None
    assert second is None


def test_a_job_abandoned_by_a_crashed_worker_is_recovered_after_its_lease() -> None:
    clock = Clock()

    async def scenario(factory: Factory) -> tuple[int | None, int | None, str]:
        job_pk = await _enqueue(factory)
        crashed = DeletionProcessor(factory, [FakeDestination()], clock=clock)
        await crashed._claim_next()  # the worker dies right after claiming
        survivor = DeletionProcessor(factory, [FakeDestination()], clock=clock)
        before_lease = await survivor._claim_next()
        clock.advance(timedelta(minutes=6))
        await survivor.run_once()
        return before_lease, job_pk, (await _job(factory, job_pk)).state

    before_lease, _, final_state = _run(scenario)

    assert before_lease is None
    assert final_state == JobState.COMPLETED.value


def test_a_job_that_keeps_being_abandoned_ends_dead_instead_of_looping_forever() -> None:
    clock = Clock()

    async def scenario(factory: Factory) -> DeletionJob:
        job_pk = await _enqueue(factory, max_attempts=2)
        worker = DeletionProcessor(factory, [FakeDestination()], clock=clock)
        for _ in range(3):  # claimed, then the worker dies, three times
            await worker._claim_next()
            clock.advance(timedelta(minutes=6))
        await worker.run_once()
        return await _job(factory, job_pk)

    job = _run(scenario)

    assert job.state == JobState.DEAD.value
    assert job.last_failure == "unexpected"
