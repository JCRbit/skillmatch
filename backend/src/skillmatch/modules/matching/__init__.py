"""Matching module exports (M-01 fit card + M-03 semantic signal)."""

from skillmatch.modules.matching.engine import CandidateSnapshot, build_fit_card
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
    "RULE_VERSION",
    "CandidateSnapshot",
    "EvidenceSource",
    "FitCard",
    "FitState",
    "ObjectiveConditionResult",
    "RequirementEvidence",
    "RequirementKind",
    "RequirementResult",
    "SemanticSignal",
    "build_fit_card",
    "build_semantic_signal",
    "normalize_cosine_similarity",
]
