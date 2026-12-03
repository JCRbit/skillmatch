"""Unit tests for matching input versioning and concurrent run deduplication."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from types import TracebackType
from typing import cast

import pytest
from sqlalchemy import Select, Table
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from skillmatch.modules.candidates.matching import (
    CandidateEvidenceMatchData,
    CandidateMatchData,
    CandidateSkillMatchData,
)
from skillmatch.modules.jobs.matching import VacancyMatchData
from skillmatch.modules.matching.engine import CandidateSnapshot, build_fit_card
from skillmatch.modules.matching.models import MatchRun
from skillmatch.modules.matching.schemas import MatchFitCardRead
from skillmatch.modules.matching.service import (
    MatchingService,
    _fingerprint,
    _idempotency_key,
)
from skillmatch.modules.matching.types import RULE_VERSION


def _inputs() -> tuple[CandidateMatchData, VacancyMatchData]:
    now = datetime(2026, 12, 3, tzinfo=UTC)
    candidate = CandidateMatchData(
        candidate_id=7,
        skills=(CandidateSkillMatchData(1, "Python", "python", "intermediate", now),),
        evidences=(CandidateEvidenceMatchData(2, "python", "Python", "confirmed", now, now),),
        work_modes=("remote",),
        contract_types=("full_time",),
        preferred_locations=("Madrid",),
    )
    vacancy = VacancyMatchData(
        id=11,
        company_id=13,
        title="Backend developer",
        description="Build APIs",
        seniority="junior",
        location="Madrid",
        work_mode="remote",
        contract_type="full_time",
        salary_min=None,
        salary_max=None,
        salary_currency=None,
        essential_skills=["Python"],
        desirable_skills=["SQL"],
        status="open",
    )
    return candidate, vacancy


def test_same_matching_inputs_produce_the_same_fingerprint_and_key() -> None:
    candidate, vacancy = _inputs()
    same_candidate, same_vacancy = _inputs()

    fingerprint = _fingerprint(candidate, vacancy)

    assert fingerprint == _fingerprint(same_candidate, same_vacancy)
    assert _idempotency_key(candidate, vacancy, fingerprint) == _idempotency_key(
        same_candidate, same_vacancy, _fingerprint(same_candidate, same_vacancy)
    )


def test_relevant_vacancy_changes_generate_a_new_key() -> None:
    candidate, vacancy = _inputs()
    changed_vacancy = replace(vacancy, essential_skills=["Rust"])
    fingerprint = _fingerprint(candidate, vacancy)

    assert fingerprint != _fingerprint(candidate, changed_vacancy)
    assert _idempotency_key(candidate, vacancy, fingerprint) != _idempotency_key(
        candidate, changed_vacancy, _fingerprint(candidate, changed_vacancy)
    )


def test_idempotency_key_is_scoped_to_candidate_and_vacancy() -> None:
    candidate, vacancy = _inputs()
    fingerprint = _fingerprint(candidate, vacancy)
    other_candidate = replace(candidate, candidate_id=candidate.candidate_id + 1)
    other_vacancy = replace(vacancy, id=vacancy.id + 1)

    assert _idempotency_key(candidate, vacancy, fingerprint) != _idempotency_key(
        other_candidate, vacancy, _fingerprint(other_candidate, vacancy)
    )
    assert _idempotency_key(candidate, vacancy, fingerprint) != _idempotency_key(
        candidate, other_vacancy, _fingerprint(candidate, other_vacancy)
    )


class _Result:
    def __init__(self, value: MatchRun | None) -> None:
        self.value = value

    def scalar_one_or_none(self) -> MatchRun | None:
        return self.value


class _Savepoint:
    async def __aenter__(self) -> "_Savepoint":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        return False


class _ConcurrentInsertSession:
    """Minimal session double: a competing request wins the unique-key insert."""

    def __init__(self, winning_run: MatchRun) -> None:
        self.winning_run = winning_run
        self.query_count = 0

    async def execute(self, _statement: Select[tuple[MatchRun]]) -> _Result:
        self.query_count += 1
        return _Result(None if self.query_count == 1 else self.winning_run)

    def begin_nested(self) -> _Savepoint:
        return _Savepoint()

    def add(self, _instance: MatchRun) -> None:
        return None

    async def flush(self) -> None:
        raise IntegrityError("insert", {}, RuntimeError("unique idempotency key conflict"))


def test_concurrent_idempotent_insert_returns_the_winning_run() -> None:
    candidate, vacancy = _inputs()
    fit_card = MatchFitCardRead.from_fit_card(
        build_fit_card(
            CandidateSnapshot(
                candidate_id=candidate.candidate_id,
                skills=candidate.skills,
                evidences=candidate.evidences,
                work_modes=candidate.work_modes,
                contract_types=candidate.contract_types,
                preferred_locations=candidate.preferred_locations,
            ),
            vacancy,
        )
    )
    winning_run = MatchRun(
        id=99,
        candidate_id=candidate.candidate_id,
        vacancy_id=vacancy.id,
        rule_version=RULE_VERSION,
        input_fingerprint=_fingerprint(candidate, vacancy),
        idempotency_key=_idempotency_key(candidate, vacancy, _fingerprint(candidate, vacancy)),
        result=fit_card.model_dump(mode="json"),
        run_at=datetime(2026, 12, 3, tzinfo=UTC),
    )
    service = MatchingService(cast(AsyncSession, _ConcurrentInsertSession(winning_run)))

    result = asyncio.run(service._run(candidate, vacancy, recompute=False))

    assert result.run_id == winning_run.id
    assert result.is_stale is False


def test_database_rejects_duplicate_non_null_idempotency_keys() -> None:
    async def _verify_unique_index() -> None:
        engine = create_async_engine("sqlite+aiosqlite://")
        try:
            async with engine.begin() as connection:
                match_run_table = cast(Table, MatchRun.__table__)
                await connection.run_sync(
                    lambda sync_connection: match_run_table.create(sync_connection)
                )
            factory = async_sessionmaker(engine, expire_on_commit=False)
            async with factory() as session:
                values = {
                    "candidate_id": 7,
                    "vacancy_id": 11,
                    "rule_version": RULE_VERSION,
                    "input_fingerprint": "a" * 64,
                    "idempotency_key": "b" * 64,
                    "result": {"fit_card": "synthetic"},
                }
                session.add(MatchRun(**values))
                await session.commit()
                session.add(MatchRun(**values))
                with pytest.raises(IntegrityError):
                    await session.commit()
                await session.rollback()
        finally:
            await engine.dispose()

    asyncio.run(_verify_unique_index())
