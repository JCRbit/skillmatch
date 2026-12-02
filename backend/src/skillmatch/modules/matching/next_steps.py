"""F-10: deterministic next-step plans based on M-01 fit-card gaps."""

from __future__ import annotations

from dataclasses import dataclass

from skillmatch.modules.matching.types import (
    FitCard,
    FitState,
    RequirementKind,
    RequirementResult,
)

NEXT_STEPS_RULE_VERSION = "f10-next-steps-v1"
DEFAULT_STEP_COUNT = 3


@dataclass(frozen=True)
class NextStep:
    """One actionable recommendation linked to a vacancy requirement."""

    step_id: str
    requirement: str
    requirement_kind: RequirementKind
    previous_state: FitState
    action: str
    rationale: str
    evidence_to_generate: str


@dataclass(frozen=True)
class NextStepsPlan:
    """Deterministic candidate action plan for a vacancy."""

    candidate_id: int
    vacancy_id: int
    rule_version: str
    fit_card_rule_version: str
    requested_step_count: int
    steps: tuple[NextStep, ...]

    @property
    def is_complete(self) -> bool:
        """Whether the plan contains the requested number of steps."""
        return len(self.steps) == self.requested_step_count


def _normalise_requirement(requirement: str) -> str:
    return " ".join(requirement.casefold().split())


def _gap_step(result: RequirementResult, index: int) -> NextStep:
    """Build an action for a partial or pending skill requirement."""
    if result.state == FitState.PARTIAL:
        action = f"Completa y valida la evidencia existente para {result.requirement}."
        rationale = (
            "Ya existe una habilidad declarada o una evidencia propuesta, "
            "pero todavía necesita respaldo verificable."
        )
        evidence = (
            f"Una evidencia revisable de {result.requirement}, vinculada a un "
            "proyecto y con una descripción de la contribución realizada."
        )
    else:
        action = f"Realiza una pequeña actividad práctica que demuestre {result.requirement}."
        rationale = (
            "La ficha no encuentra evidencia para este requisito; "
            "esto indica información pendiente, no una carencia definitiva."
        )
        evidence = (
            f"Un proyecto, ejercicio o entregable que muestre el uso de "
            f"{result.requirement}, acompañado de una explicación del trabajo."
        )

    return NextStep(
        step_id=f"step-{index}",
        requirement=result.requirement,
        requirement_kind=result.kind,
        previous_state=result.state,
        action=action,
        rationale=rationale,
        evidence_to_generate=evidence,
    )


def _reinforcement_step(result: RequirementResult, index: int, variant: int) -> NextStep:
    """Build a distinct complementary evidence action for a covered skill."""
    actions = (
        (
            f"Añade un segundo ejemplo práctico de {result.requirement} "
            "en un proyecto diferente o en una ampliación del existente.",
            (
                f"Una evidencia independiente de {result.requirement}, "
                "con un entregable y una explicación concreta de la contribución."
            ),
        ),
        (
            f"Incorpora pruebas o validaciones que demuestren el uso de "
            f"{result.requirement} en un proyecto.",
            (
                f"Un conjunto de pruebas, resultados de validación y una "
                f"explicación de cómo demuestran el uso de {result.requirement}."
            ),
        ),
        (
            f"Documenta una demostración técnica del uso de {result.requirement}.",
            (
                f"Una demostración reproducible de {result.requirement}, "
                "con instrucciones y documentación técnica."
            ),
        ),
    )
    action, evidence = actions[variant % len(actions)]

    return NextStep(
        step_id=f"step-{index}",
        requirement=result.requirement,
        requirement_kind=result.kind,
        previous_state=result.state,
        action=action,
        rationale=(
            "El requisito ya aparece cubierto. Esta acción busca aportar "
            "evidencia complementaria, no corregir una brecha."
        ),
        evidence_to_generate=evidence,
    )


def build_next_steps_plan(
    fit_card: FitCard,
    step_count: int = DEFAULT_STEP_COUNT,
) -> NextStepsPlan:
    """Build up to three deterministic actions from an M-01 fit card.

    Essential gaps take priority over desirable gaps. Partial requirements
    are prioritised because there is already a declaration or proposal to
    complete. Covered requirements can provide complementary evidence
    actions when fewer than three gaps are available.

    Objective conditions are intentionally excluded.
    """
    if step_count < 1:
        raise ValueError("step_count must be at least 1")

    skill_results = (
        *fit_card.essential_results,
        *fit_card.desirable_results,
    )

    seen: set[str] = set()
    unique_results: list[RequirementResult] = []
    for result in skill_results:
        key = _normalise_requirement(result.requirement)
        if key and key not in seen:
            seen.add(key)
            unique_results.append(result)

    essential_gaps = [
        result
        for result in unique_results
        if result.kind == RequirementKind.ESSENTIAL_SKILL
        and result.state in {FitState.PARTIAL, FitState.PENDING}
    ]
    desirable_gaps = [
        result
        for result in unique_results
        if result.kind == RequirementKind.DESIRABLE_SKILL
        and result.state in {FitState.PARTIAL, FitState.PENDING}
    ]

    # Complete existing declarations/proposals before creating evidence
    # from scratch, while keeping essential requirements ahead of desirable.
    ordered_gaps = [result for result in essential_gaps if result.state == FitState.PARTIAL]
    ordered_gaps.extend(result for result in essential_gaps if result.state == FitState.PENDING)
    ordered_gaps.extend(result for result in desirable_gaps if result.state == FitState.PARTIAL)
    ordered_gaps.extend(result for result in desirable_gaps if result.state == FitState.PENDING)

    selected: list[NextStep] = []
    for result in ordered_gaps[:step_count]:
        selected.append(_gap_step(result, len(selected) + 1))

    # Fill remaining slots with distinct complementary evidence actions.
    # A covered skill is never represented as a gap.
    covered = [result for result in unique_results if result.state == FitState.COVERED]

    variant = 0
    while covered and len(selected) < step_count:
        for result in covered:
            if len(selected) >= step_count:
                break
            selected.append(
                _reinforcement_step(
                    result,
                    len(selected) + 1,
                    variant,
                )
            )
            variant += 1

    return NextStepsPlan(
        candidate_id=fit_card.candidate_id,
        vacancy_id=fit_card.vacancy_id,
        rule_version=NEXT_STEPS_RULE_VERSION,
        fit_card_rule_version=fit_card.rule_version,
        requested_step_count=step_count,
        steps=tuple(selected),
    )
