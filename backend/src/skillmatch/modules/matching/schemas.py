"""Pydantic response schemas for matching features."""

from pydantic import BaseModel

from skillmatch.modules.matching.next_steps import NextStep, NextStepsPlan
from skillmatch.modules.matching.types import FitState, RequirementKind


class NextStepRead(BaseModel):
    """One actionable next step linked to a vacancy requirement."""

    step_id: str
    requirement: str
    requirement_kind: RequirementKind
    previous_state: FitState
    action: str
    rationale: str
    evidence_to_generate: str

    @classmethod
    def from_step(cls, step: NextStep) -> "NextStepRead":
        """Build the public representation of a next step."""
        return cls(
            step_id=step.step_id,
            requirement=step.requirement,
            requirement_kind=step.requirement_kind,
            previous_state=step.previous_state,
            action=step.action,
            rationale=step.rationale,
            evidence_to_generate=step.evidence_to_generate,
        )


class NextStepsPlanRead(BaseModel):
    """Public representation of a candidate's next-steps plan."""

    vacancy_id: int
    rule_version: str
    fit_card_rule_version: str
    requested_step_count: int
    is_complete: bool
    steps: list[NextStepRead]

    @classmethod
    def from_plan(cls, plan: NextStepsPlan) -> "NextStepsPlanRead":
        """Build the public representation of a next-steps plan."""
        return cls(
            vacancy_id=plan.vacancy_id,
            rule_version=plan.rule_version,
            fit_card_rule_version=plan.fit_card_rule_version,
            requested_step_count=plan.requested_step_count,
            is_complete=plan.is_complete,
            steps=[NextStepRead.from_step(step) for step in plan.steps],
        )
