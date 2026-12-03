"""F-10: deterministic next-step plan tests."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from skillmatch.modules.matching import (
    NEXT_STEPS_RULE_VERSION,
    RULE_VERSION,
    EvidenceSource,
    FitCard,
    FitState,
    RequirementKind,
    RequirementResult,
    build_next_steps_plan,
)


@dataclass(frozen=True)
class Result:
    requirement: str
    kind: RequirementKind
    state: FitState


def _result(
    requirement: str,
    kind: RequirementKind,
    state: FitState,
) -> RequirementResult:
    return RequirementResult(
        kind=kind,
        requirement=requirement,
        state=state,
        source=EvidenceSource.NONE,
        observed_at=None,
        rule_version=RULE_VERSION,
        explanation="Test result",
    )


def _card(
    essential: tuple[RequirementResult, ...] = (),
    desirable: tuple[RequirementResult, ...] = (),
    objectives: tuple[RequirementResult, ...] = (),
) -> FitCard:
    return FitCard(
        candidate_id=7,
        vacancy_id=42,
        rule_version=RULE_VERSION,
        essential_results=essential,
        desirable_results=desirable,
        objective_results=objectives,  # type: ignore[arg-type]
        coverage_numerator=0,
        coverage_denominator=len(essential),
    )


def test_builds_three_steps_from_essential_gaps_first() -> None:
    card = _card(
        essential=(
            _result("Python", RequirementKind.ESSENTIAL_SKILL, FitState.PENDING),
            _result("FastAPI", RequirementKind.ESSENTIAL_SKILL, FitState.PARTIAL),
        ),
        desirable=(
            _result("Docker", RequirementKind.DESIRABLE_SKILL, FitState.PENDING),
            _result("PostgreSQL", RequirementKind.DESIRABLE_SKILL, FitState.PENDING),
        ),
    )

    plan = build_next_steps_plan(card)

    assert len(plan.steps) == 3
    assert [step.requirement for step in plan.steps] == [
        "FastAPI",
        "Python",
        "Docker",
    ]
    assert plan.steps[0].previous_state == FitState.PARTIAL
    assert plan.steps[1].previous_state == FitState.PENDING
    assert all(step.evidence_to_generate for step in plan.steps)


def test_partial_gap_recommends_completing_existing_evidence() -> None:
    card = _card(
        essential=(_result("Python", RequirementKind.ESSENTIAL_SKILL, FitState.PARTIAL),),
    )

    plan = build_next_steps_plan(card)

    step = plan.steps[0]
    assert "valida" in step.action.lower()
    assert "propuesta" in step.rationale.lower() or "declarada" in step.rationale.lower()
    assert "Python" in step.evidence_to_generate


def test_pending_gap_recommends_generating_new_evidence() -> None:
    card = _card(
        essential=(_result("SQL", RequirementKind.ESSENTIAL_SKILL, FitState.PENDING),),
    )

    plan = build_next_steps_plan(card)

    step = plan.steps[0]
    assert "actividad práctica" in step.action.lower()
    assert "pendiente" in step.rationale.lower()
    assert "SQL" in step.evidence_to_generate


def test_covered_requirements_are_used_for_complementary_evidence() -> None:
    card = _card(
        essential=(_result("Python", RequirementKind.ESSENTIAL_SKILL, FitState.COVERED),),
    )

    plan = build_next_steps_plan(card)

    assert len(plan.steps) == 3
    assert plan.is_complete
    assert all(step.previous_state == FitState.COVERED for step in plan.steps)
    assert all("complementaria" in step.rationale.lower() for step in plan.steps)
    assert len({step.action for step in plan.steps}) == 3
    assert len({step.evidence_to_generate for step in plan.steps}) == 3
    assert all(step.requirement == "Python" for step in plan.steps)


def test_objective_conditions_never_generate_steps() -> None:
    card = _card(
        objectives=(
            _result(
                "work_mode",
                RequirementKind.OBJECTIVE_CONDITION,
                FitState.NOT_COVERED,
            ),
            _result(
                "seniority",
                RequirementKind.OBJECTIVE_CONDITION,
                FitState.PENDING,
            ),
        ),
    )

    plan = build_next_steps_plan(card)

    assert plan.steps == ()


def test_plan_deduplicates_requirements_case_insensitively() -> None:
    card = _card(
        essential=(_result("Python", RequirementKind.ESSENTIAL_SKILL, FitState.PENDING),),
        desirable=(_result(" python ", RequirementKind.DESIRABLE_SKILL, FitState.PENDING),),
    )

    plan = build_next_steps_plan(card)

    assert len(plan.steps) == 1
    assert plan.steps[0].requirement == "Python"


def test_plan_exposes_its_own_rule_version_and_fit_card_version() -> None:
    card = _card(
        essential=(_result("Python", RequirementKind.ESSENTIAL_SKILL, FitState.PENDING),),
    )

    plan = build_next_steps_plan(card)

    assert plan.candidate_id == 7
    assert plan.vacancy_id == 42
    assert plan.rule_version == NEXT_STEPS_RULE_VERSION
    assert plan.fit_card_rule_version == RULE_VERSION


def test_custom_step_count_is_supported() -> None:
    card = _card(
        essential=(
            _result("Python", RequirementKind.ESSENTIAL_SKILL, FitState.PENDING),
            _result("FastAPI", RequirementKind.ESSENTIAL_SKILL, FitState.PENDING),
        ),
    )

    plan = build_next_steps_plan(card, step_count=1)

    assert len(plan.steps) == 1
    assert plan.steps[0].requirement == "Python"


def test_step_count_must_be_positive() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        build_next_steps_plan(_card(), step_count=0)


def test_plan_does_not_invent_steps_without_skill_requirements() -> None:
    plan = build_next_steps_plan(_card())

    assert plan.steps == ()
    assert not plan.is_complete
