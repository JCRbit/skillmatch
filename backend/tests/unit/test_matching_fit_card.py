"""M-01: requirement-level fit card engine tests."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from skillmatch.modules.matching import (
    RULE_VERSION,
    CandidateSnapshot,
    EvidenceSource,
    FitState,
    RequirementKind,
    build_fit_card,
)


@dataclass
class Skill:
    id: int
    name: str
    name_key: str
    level: str
    updated_at: datetime | None = None


@dataclass
class Evidence:
    id: int
    canonical_id: str
    skill_label: str
    status: str
    updated_at: datetime | None = None
    created_at: datetime | None = None


@dataclass
class Vacancy:
    id: int
    seniority: str = "junior"
    location: str | None = "Madrid"
    work_mode: str = "remote"
    contract_type: str = "full_time"
    salary_min: int | None = 20000
    salary_max: int | None = 30000
    essential_skills: list[str] = None  # type: ignore[assignment]
    desirable_skills: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.essential_skills is None:
            self.essential_skills = []
        if self.desirable_skills is None:
            self.desirable_skills = []


def _dt(hour: int = 10) -> datetime:
    return datetime(2026, 12, 1, hour, 0, tzinfo=UTC)


def test_confirmed_evidence_covers_essential_skill() -> None:
    candidate = CandidateSnapshot(
        candidate_id=1,
        skills=(),
        evidences=(Evidence(1, "python", "Python", "confirmed", updated_at=_dt()),),
        work_modes=("remote",),
        contract_types=("full_time",),
        preferred_locations=("Madrid",),
    )
    vacancy = Vacancy(id=10, essential_skills=["python"], desirable_skills=[])

    card = build_fit_card(candidate, vacancy)

    assert card.rule_version == RULE_VERSION
    assert card.coverage_numerator == 1
    assert card.coverage_denominator == 1
    result = card.essential_results[0]
    assert result.kind == RequirementKind.ESSENTIAL_SKILL
    assert result.state == FitState.COVERED
    assert result.source == EvidenceSource.CONFIRMED_EVIDENCE
    assert result.observed_at == _dt()


def test_declared_skill_without_evidence_is_partial() -> None:
    candidate = CandidateSnapshot(
        candidate_id=1,
        skills=(Skill(1, "Python", "python", "intermediate", updated_at=_dt(9)),),
        evidences=(),
        work_modes=("remote",),
        contract_types=("full_time",),
        preferred_locations=("Madrid",),
    )
    vacancy = Vacancy(id=10, essential_skills=["python"])

    card = build_fit_card(candidate, vacancy)

    result = card.essential_results[0]
    assert result.state == FitState.PARTIAL
    assert result.source == EvidenceSource.DECLARED_SKILL
    assert result.observed_at == _dt(9)
    assert "pending" in result.explanation.lower()


def test_missing_evidence_is_pending_no_auto_rejection() -> None:
    candidate = CandidateSnapshot(candidate_id=1, skills=(), evidences=())
    vacancy = Vacancy(id=10, essential_skills=["python", "sql"])

    card = build_fit_card(candidate, vacancy)

    assert all(r.state == FitState.PENDING for r in card.essential_results)
    assert all(r.source == EvidenceSource.NONE for r in card.essential_results)
    assert card.coverage_numerator == 0
    assert card.coverage_denominator == 2
    # No automatic rejection: states are pending, not a rejected decision.
    assert FitState.NOT_COVERED not in {r.state for r in card.essential_results}


def test_proposed_evidence_is_partial() -> None:
    candidate = CandidateSnapshot(
        candidate_id=1,
        skills=(),
        evidences=(Evidence(1, "python", "Python", "proposed", updated_at=_dt()),),
    )
    vacancy = Vacancy(id=10, essential_skills=["python"])

    result = build_fit_card(candidate, vacancy).essential_results[0]

    assert result.state == FitState.PARTIAL
    assert result.source == EvidenceSource.PROPOSED_EVIDENCE


def test_desirable_skills_evaluated_separately() -> None:
    candidate = CandidateSnapshot(
        candidate_id=1,
        skills=(Skill(1, "Docker", "docker", "beginner"),),
        evidences=(),
    )
    vacancy = Vacancy(id=10, essential_skills=["python"], desirable_skills=["docker"])

    card = build_fit_card(candidate, vacancy)

    assert card.essential_results[0].state == FitState.PENDING
    assert card.desirable_results[0].kind == RequirementKind.DESIRABLE_SKILL
    assert card.desirable_results[0].state == FitState.PARTIAL
    # Desirable does not count in essential coverage denominator
    assert card.coverage_denominator == 1
    assert card.coverage_numerator == 0


def test_objective_conditions_reported_separately() -> None:
    candidate = CandidateSnapshot(
        candidate_id=1,
        skills=(),
        evidences=(),
        work_modes=("onsite",),
        contract_types=("full_time",),
        preferred_locations=("Barcelona",),
    )
    vacancy = Vacancy(
        id=10,
        essential_skills=[],
        work_mode="remote",
        contract_type="full_time",
        location="Madrid",
        salary_min=20000,
        salary_max=30000,
    )

    card = build_fit_card(candidate, vacancy)
    by_req = {r.requirement: r for r in card.objective_results}

    assert by_req["work_mode"].kind == RequirementKind.OBJECTIVE_CONDITION
    assert by_req["work_mode"].state == FitState.NOT_COVERED
    assert by_req["contract_type"].state == FitState.COVERED
    assert by_req["location"].state == FitState.NOT_COVERED
    assert by_req["salary"].state == FitState.PENDING
    assert by_req["seniority"].state == FitState.PENDING
    # Objective conditions do not create automatic rejection of the card
    assert card.rule_version == RULE_VERSION


def test_coverage_ratio_handles_no_essential_requirements() -> None:
    candidate = CandidateSnapshot(candidate_id=1, skills=(), evidences=())
    vacancy = Vacancy(id=10, essential_skills=[], desirable_skills=["docker"])

    card = build_fit_card(candidate, vacancy)

    assert card.coverage_denominator == 0
    assert card.coverage_numerator == 0
    assert card.coverage_ratio == 0.0
