"""HTTP schemas for persisted requirement-level match results."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from skillmatch.modules.candidates import CandidateProjection
from skillmatch.modules.jobs import VacancyMatchData
from skillmatch.modules.matching.models import MatchRun
from skillmatch.modules.matching.next_steps import NextStep, NextStepsPlan
from skillmatch.modules.matching.types import (
    FitCard,
    FitState,
    RequirementKind,
    RequirementResult,
)


class MatchRequirementEvidenceRead(BaseModel):
    """Evidence metadata supporting a requirement result, without internal row identifiers."""

    source: str
    label: str | None = None
    observed_at: date | datetime | None = None
    detail: str | None = None


class MatchRequirementRead(BaseModel):
    """Status and explainability for one requirement."""

    kind: RequirementKind
    requirement: str
    state: FitState
    source: str
    observed_at: date | datetime | None = None
    rule_version: str
    evidences: list[MatchRequirementEvidenceRead] = Field(default_factory=list)
    explanation: str

    @classmethod
    def from_result(cls, result: RequirementResult) -> "MatchRequirementRead":
        """Build a public requirement result without exposing evidence row IDs."""
        return cls(
            kind=result.kind,
            requirement=result.requirement,
            state=result.state,
            source=result.source.value,
            observed_at=result.observed_at,
            rule_version=result.rule_version,
            evidences=[
                MatchRequirementEvidenceRead(
                    source=evidence.source.value,
                    label=evidence.label,
                    observed_at=evidence.observed_at,
                    detail=evidence.detail,
                )
                for evidence in result.evidences
            ],
            explanation=result.explanation,
        )


class EvidenceCoverageRead(BaseModel):
    """Availability of evidence to evaluate skill requirements, not candidate suitability."""

    numerator: int = Field(ge=0, description="Requirements with some evidence to evaluate.")
    denominator: int = Field(ge=0, description="Essential plus desirable skill requirements.")
    ratio: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description="Numerator / denominator, or null when no skill requirements exist.",
    )


class MatchFitCardRead(BaseModel):
    """One M-01 fit card with separate objective conditions and evidence coverage."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: int
    vacancy_id: int
    rule_version: str
    essential_results: list[MatchRequirementRead]
    desirable_results: list[MatchRequirementRead]
    objective_results: list[MatchRequirementRead]
    evidence_coverage: EvidenceCoverageRead

    @classmethod
    def from_fit_card(cls, card: FitCard) -> "MatchFitCardRead":
        """Convert M-01's common fit-card output to the M-02 API contract."""
        skill_results = (*card.essential_results, *card.desirable_results)
        denominator = len(skill_results)
        numerator = sum(1 for result in skill_results if result.source.value != "none")
        return cls(
            candidate_id=card.candidate_id,
            vacancy_id=card.vacancy_id,
            rule_version=card.rule_version,
            essential_results=[
                MatchRequirementRead.from_result(result) for result in card.essential_results
            ],
            desirable_results=[
                MatchRequirementRead.from_result(result) for result in card.desirable_results
            ],
            objective_results=[
                MatchRequirementRead.from_result(result) for result in card.objective_results
            ],
            evidence_coverage=EvidenceCoverageRead(
                numerator=numerator,
                denominator=denominator,
                ratio=numerator / denominator if denominator else None,
            ),
        )


class MatchRunRead(BaseModel):
    """Persisted match result and whether its inputs still match current data."""

    run_id: int
    candidate_id: int
    vacancy_id: int
    rule_version: str
    run_at: datetime
    is_stale: bool
    fit_card: MatchFitCardRead

    @classmethod
    def from_run(cls, run: MatchRun, *, is_stale: bool) -> "MatchRunRead":
        """Build a response from an immutable run snapshot."""
        fit_card = MatchFitCardRead.model_validate(run.result)
        return cls(
            run_id=run.id,
            candidate_id=run.candidate_id,
            vacancy_id=run.vacancy_id,
            rule_version=run.rule_version,
            run_at=run.run_at,
            is_stale=is_stale,
            fit_card=fit_card,
        )


class CandidateMatchRead(BaseModel):
    """Blind, consent-scoped candidate view and the corresponding match run."""

    candidate_id: int
    profile: CandidateProjection
    match: MatchRunRead


class VacancyOpportunityRead(BaseModel):
    """Public fields of an open vacancy discoverable by a candidate."""

    vacancy_id: int
    title: str
    description: str
    seniority: str
    location: str | None
    work_mode: str
    contract_type: str
    salary_min: int | None
    salary_max: int | None
    salary_currency: str | None
    essential_skills: list[str]
    desirable_skills: list[str]

    @classmethod
    def from_vacancy(cls, vacancy: VacancyMatchData) -> "VacancyOpportunityRead":
        """Build the candidate-facing allowlist without company ids or status fields."""
        return cls(
            vacancy_id=vacancy.id,
            title=vacancy.title,
            description=vacancy.description,
            seniority=vacancy.seniority,
            location=vacancy.location,
            work_mode=vacancy.work_mode,
            contract_type=vacancy.contract_type,
            salary_min=vacancy.salary_min,
            salary_max=vacancy.salary_max,
            salary_currency=vacancy.salary_currency,
            essential_skills=list(vacancy.essential_skills),
            desirable_skills=list(vacancy.desirable_skills),
        )


class VacancyMatchRead(BaseModel):
    """Open opportunity and its current match run for a candidate."""

    vacancy: VacancyOpportunityRead
    match: MatchRunRead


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
