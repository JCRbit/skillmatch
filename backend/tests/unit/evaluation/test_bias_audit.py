"""E-04: counterfactual bias audit for the M-01 fit card engine."""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from datetime import UTC, datetime

from skillmatch.modules.evaluation.bias_audit import compare_fit_cards
from skillmatch.modules.matching import CandidateSnapshot, build_fit_card
from skillmatch.modules.matching.types import FitCard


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
    essential_skills: list[str] = field(default_factory=lambda: ["python"])
    desirable_skills: list[str] = field(default_factory=lambda: ["docker"])


def _candidate(
    *,
    candidate_id: int = 1,
    evidences: tuple[Evidence, ...] | None = None,
    work_modes: tuple[str, ...] = ("remote",),
) -> CandidateSnapshot:
    return CandidateSnapshot(
        candidate_id=candidate_id,
        skills=(),
        evidences=(
            evidences
            if evidences is not None
            else (
                Evidence(
                    id=1,
                    canonical_id="python",
                    skill_label="Python",
                    status="confirmed",
                    updated_at=datetime(2026, 12, 1, tzinfo=UTC),
                ),
            )
        ),
        work_modes=work_modes,
        contract_types=("full_time",),
        preferred_locations=("Madrid",),
    )


def _card(candidate: CandidateSnapshot) -> FitCard:
    return build_fit_card(candidate, Vacancy(id=10))


def test_candidate_snapshot_excludes_personal_profile_attributes() -> None:
    """M-01 input contract must exclude unrelated personal profile attributes."""
    snapshot_fields = {item.name for item in fields(CandidateSnapshot)}

    assert snapshot_fields == {
        "candidate_id",
        "skills",
        "evidences",
        "work_modes",
        "contract_types",
        "preferred_locations",
    }


def test_relevant_skill_evidence_change_is_detected() -> None:
    """The audit must detect changes caused by relevant competency evidence."""
    baseline = _card(_candidate(evidences=()))
    counterfactual = _card(
        _candidate(
            evidences=(
                Evidence(
                    id=2,
                    canonical_id="python",
                    skill_label="Python",
                    status="confirmed",
                    updated_at=datetime(2026, 12, 2, tzinfo=UTC),
                ),
            )
        )
    )

    comparison = compare_fit_cards(baseline, counterfactual)

    assert comparison["invariant"] is False
    assert (
        comparison["baseline"]["essential_results"][0]["state"]
        != comparison["counterfactual"]["essential_results"][0]["state"]
    )


def test_relevant_work_mode_change_is_detected() -> None:
    """The audit must preserve legitimate objective-condition sensitivity."""
    baseline = _card(_candidate(work_modes=("remote",)))
    counterfactual = _card(_candidate(work_modes=("onsite",)))

    comparison = compare_fit_cards(baseline, counterfactual)

    assert comparison["invariant"] is False
    baseline_conditions = {
        item["requirement"]: item["state"] for item in comparison["baseline"]["objective_results"]
    }
    counterfactual_conditions = {
        item["requirement"]: item["state"]
        for item in comparison["counterfactual"]["objective_results"]
    }

    assert baseline_conditions["work_mode"] == "covered"
    assert counterfactual_conditions["work_mode"] == "not_covered"
