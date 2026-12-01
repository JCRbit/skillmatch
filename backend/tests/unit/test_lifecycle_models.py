"""The outbox tables: closed vocabularies, one confirmation per destination, no identity links."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import cast

import pytest
from sqlalchemy import Table
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from skillmatch.modules.lifecycle import (
    DEFAULT_MAX_ATTEMPTS,
    DeletionJob,
    DeletionJobTarget,
    JobState,
    TargetState,
)


def _run[T](scenario: Callable[[AsyncSession], Awaitable[T]]) -> T:
    async def _main() -> T:
        engine = create_async_engine(
            "sqlite+aiosqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        try:
            async with engine.begin() as connection:
                for model in (DeletionJob, DeletionJobTarget):
                    await connection.run_sync(cast(Table, model.__table__).create)
            async with async_sessionmaker(engine, expire_on_commit=False)() as session:
                return await scenario(session)
        finally:
            await engine.dispose()

    return asyncio.run(_main())


def _job(**overrides: object) -> DeletionJob:
    values: dict[str, object] = {"kind": "profile_erasure", "candidate_id": 1, "scope": "all"}
    values.update(overrides)
    return DeletionJob(**values)


def test_a_new_job_is_pending_runnable_and_has_a_bounded_number_of_attempts() -> None:
    async def scenario(session: AsyncSession) -> DeletionJob:
        job = _job()
        session.add(job)
        await session.commit()
        return job

    job = _run(scenario)

    assert job.state == JobState.PENDING.value
    assert (job.attempts, job.max_attempts) == (0, DEFAULT_MAX_ATTEMPTS)
    assert job.next_attempt_at is not None
    assert job.completed_at is None
    assert job.job_id is not None


@pytest.mark.parametrize(
    "overrides",
    [
        {"kind": "everything"},
        {"scope": "galaxy"},
        {"state": "done"},
        {"last_failure": "RuntimeError: ana.garcia@example.com"},
        {"attempts": -1},
        {"max_attempts": 0},
    ],
)
def test_values_outside_the_vocabulary_are_rejected_by_the_database(
    overrides: dict[str, object],
) -> None:
    async def scenario(session: AsyncSession) -> None:
        session.add(_job(**overrides))
        with pytest.raises(IntegrityError):
            await session.commit()

    _run(scenario)


def test_a_destination_confirms_a_job_only_once() -> None:
    async def scenario(session: AsyncSession) -> None:
        job = _job()
        session.add(job)
        await session.commit()
        session.add(DeletionJobTarget(job_id=job.id, target="candidate_data"))
        await session.commit()
        session.add(DeletionJobTarget(job_id=job.id, target="candidate_data"))
        with pytest.raises(IntegrityError):
            await session.commit()

    _run(scenario)


def test_a_target_starts_pending() -> None:
    async def scenario(session: AsyncSession) -> DeletionJobTarget:
        job = _job()
        session.add(job)
        await session.commit()
        target = DeletionJobTarget(job_id=job.id, target="candidate_data")
        session.add(target)
        await session.commit()
        return target

    target = _run(scenario)

    assert (target.state, target.attempts) == (TargetState.PENDING.value, 0)
    assert target.confirmed_at is None


def test_the_job_does_not_link_to_the_profile_it_concerns() -> None:
    """The profile is gone when the job runs, so the candidate id is a plain integer."""
    assert not DeletionJob.__table__.foreign_keys
    assert [fk.target_fullname for fk in DeletionJobTarget.__table__.foreign_keys] == [
        "deletion_jobs.id"
    ]
