"""Unit coverage of the public M-02 evidence coverage calculation."""

from datetime import UTC, datetime

import pytest

from skillmatch.modules.matching.schemas import MatchFitCardRead
from skillmatch.modules.matching.types import (
    RULE_VERSION,
    EvidenceSource,
    FitCard,
    FitState,
    ObjectiveConditionResult,
    RequirementEvidence,
    RequirementKind,
    RequirementResult,
)


def _skill_result(
    requirement: str, *, kind: RequirementKind, source: EvidenceSource, state: FitState
) -> RequirementResult:
    evidence = (
        (RequirementEvidence(source=source, label=requirement),)
        if source != EvidenceSource.NONE
        else ()
    )
    return RequirementResult(
        kind=kind,
        requirement=requirement,
        state=state,
        source=source,
        observed_at=datetime(2026, 12, 3, tzinfo=UTC) if evidence else None,
        rule_version=RULE_VERSION,
        evidences=evidence,
        explanation="Synthetic unit-test result.",
    )


def _objective_result() -> ObjectiveConditionResult:
    return ObjectiveConditionResult(
        kind=RequirementKind.OBJECTIVE_CONDITION,
        requirement="work_mode",
        state=FitState.COVERED,
        source=EvidenceSource.PROFILE,
        observed_at=None,
        rule_version=RULE_VERSION,
        explanation="The profile matches the vacancy.",
    )


def _fit_card(
    *,
    essential: tuple[RequirementResult, ...] = (),
    desirable: tuple[RequirementResult, ...] = (),
    objectives: tuple[ObjectiveConditionResult, ...] = (),
) -> FitCard:
    return FitCard(
        candidate_id=7,
        vacancy_id=11,
        rule_version=RULE_VERSION,
        essential_results=essential,
        desirable_results=desirable,
        objective_results=objectives,
        coverage_numerator=0,
        coverage_denominator=0,
    )

def test_complete_coverage_counts_both_evaluable_requirements() -> None:
    card = _fit_card(
        essential=(
            _skill_result(
                "Python",
                kind=RequirementKind.ESSENTIAL_SKILL,
                source=EvidenceSource.CONFIRMED_EVIDENCE,
                state=FitState.COVERED,
            ),
        ),
        desirable=(
            _skill_result(
                "SQL",
                kind=RequirementKind.DESIRABLE_SKILL,
                source=EvidenceSource.DECLARED_SKILL,
                state=FitState.PARTIAL,
            ),
        ),
    )

    result = MatchFitCardRead.from_fit_card(card)

    assert result.evidence_coverage.numerator == 2
    assert result.evidence_coverage.denominator == 2
    assert result.evidence_coverage.ratio == 1.0


def test_partial_coverage_counts_pending_requirement_separately() -> None:
    card = _fit_card(
        essential=(
            _skill_result(
                "Python",
                kind=RequirementKind.ESSENTIAL_SKILL,
                source=EvidenceSource.DECLARED_SKILL,
                state=FitState.PARTIAL,
            ),
        ),
        desirable=(
            _skill_result(
                "SQL",
                kind=RequirementKind.DESIRABLE_SKILL,
                source=EvidenceSource.NONE,
                state=FitState.PENDING,
            ),
        ),
    )

    result = MatchFitCardRead.from_fit_card(card)

    assert result.essential_results[0].state == FitState.PARTIAL
    assert result.desirable_results[0].state == FitState.PENDING
    assert result.evidence_coverage.numerator == 1
    assert result.evidence_coverage.denominator == 2
    assert result.evidence_coverage.ratio == 0.5


def test_no_evidence_counts_zero_of_two_requirements() -> None:
    card = _fit_card(
        essential=(
            _skill_result(
                "Python",
                kind=RequirementKind.ESSENTIAL_SKILL,
                source=EvidenceSource.NONE,
                state=FitState.PENDING,
            ),
        ),
        desirable=(
            _skill_result(
                "SQL",
                kind=RequirementKind.DESIRABLE_SKILL,
                source=EvidenceSource.NONE,
                state=FitState.PENDING,
            ),
        ),
    )

    result = MatchFitCardRead.from_fit_card(card)

    assert all(item.state == FitState.PENDING for item in result.essential_results)
    assert all(item.state == FitState.PENDING for item in result.desirable_results)
    assert result.evidence_coverage.numerator == 0
    assert result.evidence_coverage.denominator == 2
    assert result.evidence_coverage.ratio == 0.0


def test_zero_denominator_is_null_and_objectives_stay_separate() -> None:
    result = MatchFitCardRead.from_fit_card(_fit_card(objectives=(_objective_result(),)))

    assert len(result.objective_results) == 1
    assert result.evidence_coverage.numerator == 0
    assert result.evidence_coverage.denominator == 0
    assert result.evidence_coverage.ratio is None
