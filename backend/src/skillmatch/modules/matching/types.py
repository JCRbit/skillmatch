"""Types for the M-01 requirement fit card engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum

RULE_VERSION = "m01-fit-card-v1"


class RequirementKind(StrEnum):
    """Kind of requirement being evaluated."""

    ESSENTIAL_SKILL = "essential_skill"
    DESIRABLE_SKILL = "desirable_skill"
    OBJECTIVE_CONDITION = "objective_condition"


class FitState(StrEnum):
    """Requirement fit state.

    No automatic rejection: missing evidence is PENDING.
    """

    COVERED = "covered"
    PARTIAL = "partial"
    PENDING = "pending"
    NOT_COVERED = "not_covered"


class EvidenceSource(StrEnum):
    """Source backing a requirement evaluation."""

    DECLARED_SKILL = "declared_skill"
    CONFIRMED_EVIDENCE = "confirmed_evidence"
    CORRECTED_EVIDENCE = "corrected_evidence"
    PROPOSED_EVIDENCE = "proposed_evidence"
    PROFILE = "profile"
    NONE = "none"


@dataclass(frozen=True)
class RequirementEvidence:
    """Evidence/reference used to evaluate a requirement."""

    source: EvidenceSource
    reference_id: str | None = None
    label: str | None = None
    observed_at: date | datetime | None = None
    detail: str | None = None


@dataclass(frozen=True)
class RequirementResult:
    """Evaluation result for a single requirement."""

    kind: RequirementKind
    requirement: str
    state: FitState
    source: EvidenceSource
    observed_at: date | datetime | None
    rule_version: str
    evidences: tuple[RequirementEvidence, ...] = field(default_factory=tuple)
    explanation: str = ""


@dataclass(frozen=True)
class ObjectiveConditionResult(RequirementResult):
    """Objective condition evaluated separately from skill evidence."""


@dataclass(frozen=True)
class FitCard:
    """Requirement-level fit card for a candidate/vacancy pair."""

    candidate_id: int
    vacancy_id: int
    rule_version: str
    essential_results: tuple[RequirementResult, ...]
    desirable_results: tuple[RequirementResult, ...]
    objective_results: tuple[ObjectiveConditionResult, ...]
    coverage_numerator: int
    coverage_denominator: int

    @property
    def coverage_ratio(self) -> float:
        """Return essential-skill coverage ratio; 0.0 when no essentials exist."""
        if self.coverage_denominator == 0:
            return 0.0
        return self.coverage_numerator / self.coverage_denominator
