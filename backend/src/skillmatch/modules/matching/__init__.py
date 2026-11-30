"""Matching: evidence-based fit cards per requirement and ranking explanations."""

from skillmatch.modules.matching.semantic_signal import (
    SemanticSignal,
    build_semantic_signal,
    normalize_cosine_similarity,
)

__all__ = ["SemanticSignal", "build_semantic_signal", "normalize_cosine_similarity"]
