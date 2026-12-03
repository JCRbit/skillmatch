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
