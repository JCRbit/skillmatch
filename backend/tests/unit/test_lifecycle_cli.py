"""The ``skillmatch-lifecycle`` command: the operational processor of deletion jobs."""

import asyncio
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from skillmatch.cli.lifecycle import build_adapters, main
from skillmatch.core.config import get_settings
from skillmatch.core.database import Base
from skillmatch.modules.candidates.lifecycle import CandidateResidueAdapter
from skillmatch.modules.candidates.models import CandidateProfile  # noqa: F401 - registers tables
from skillmatch.modules.identity.models import User  # noqa: F401 - registers tables
from skillmatch.modules.lifecycle import DeletionJob, JobState


def _database(tmp_path: Path) -> str:
    """Create an empty database file with the whole schema and return its URL."""
    url = f"sqlite+aiosqlite:///{tmp_path / 'lifecycle.sqlite'}"

    async def _create() -> None:
        engine = create_async_engine(url)
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        await engine.dispose()

    asyncio.run(_create())
    return url


def _add_job(url: str, **values: object) -> None:
    async def _add() -> None:
        engine = create_async_engine(url)
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            defaults: dict[str, object] = {"kind": "profile_erasure", "candidate_id": 99}
            defaults.update({"scope": "all", **values})
            session.add(DeletionJob(**defaults))
            await session.commit()
        await engine.dispose()

    asyncio.run(_add())


def _states(url: str) -> list[str]:
    async def _read() -> list[str]:
        engine = create_async_engine(url)
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            result = await session.execute(select(DeletionJob.state))
            states = list(result.scalars())
        await engine.dispose()
        return states

    return asyncio.run(_read())


def test_the_registered_destinations_are_the_real_ones_that_exist_today() -> None:
    engine = create_async_engine("sqlite+aiosqlite://")
    adapters = build_adapters(async_sessionmaker(engine))

    assert [type(adapter) for adapter in adapters] == [CandidateResidueAdapter]
    assert [adapter.name for adapter in adapters] == ["candidate_data"]


def test_one_pass_processes_the_queue_and_exits_cleanly(tmp_path: Path) -> None:
    url = _database(tmp_path)
    _add_job(url)

    exit_code = main(["--once", "--database-url", url])

    assert exit_code == 0
    assert _states(url) == [JobState.COMPLETED.value]


def test_one_pass_over_an_empty_queue_is_a_success(tmp_path: Path) -> None:
    assert main(["--once", "--database-url", _database(tmp_path)]) == 0


def test_a_job_that_ends_dead_makes_the_pass_exit_with_an_error(tmp_path: Path) -> None:
    url = _database(tmp_path)
    _add_job(url, attempts=5, max_attempts=1)  # already past its attempts

    exit_code = main(["--once", "--database-url", url])

    assert exit_code == 1
    assert _states(url) == [JobState.DEAD.value]


def test_production_without_an_audit_key_refuses_to_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = _database(tmp_path)
    _add_job(url)
    monkeypatch.setenv("SKILLMATCH_ENVIRONMENT", "production")
    monkeypatch.setenv("SKILLMATCH_AUTH_SERVICE_SECRET", "x" * 40)
    get_settings.cache_clear()

    exit_code = main(["--once", "--database-url", url])

    assert exit_code == 1
    assert _states(url) == [JobState.PENDING.value]  # nothing was processed
