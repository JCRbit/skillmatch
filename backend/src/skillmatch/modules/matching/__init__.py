"""Matching module exports (M-01 fit card, M-03 semantic signal and F-10 next steps)."""

from skillmatch.modules.matching.engine import CandidateSnapshot, build_fit_card
from skillmatch.modules.matching.next_steps import (
    NEXT_STEPS_RULE_VERSION,
    NextStep,
    NextStepsPlan,
    build_next_steps_plan,
)
from skillmatch.modules.matching.semantic_signal import (
    SemanticSignal,
    build_semantic_signal,
    normalize_cosine_similarity,
)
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
    "NEXT_STEPS_RULE_VERSION",
    "RULE_VERSION",
    "CandidateSnapshot",
    "EvidenceSource",
    "FitCard",
    "FitState",
    "NextStep",
    "NextStepsPlan",
    "ObjectiveConditionResult",
    "RequirementEvidence",
    "RequirementKind",
    "RequirementResult",
    "SemanticSignal",
    "build_fit_card",
    "build_next_steps_plan",
    "build_semantic_signal",
    "normalize_cosine_similarity",
]
