"""M-01 matching fit card exports."""

from skillmatch.modules.matching.engine import CandidateSnapshot, build_fit_card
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

__all__ = [
    "RULE_VERSION",
    "CandidateSnapshot",
    "EvidenceSource",
    "FitCard",
    "FitState",
    "ObjectiveConditionResult",
    "RequirementEvidence",
    "RequirementKind",
    "RequirementResult",
    "build_fit_card",
]
