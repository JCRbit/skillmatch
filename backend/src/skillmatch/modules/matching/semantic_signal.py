"""M-03 prep: auxiliary semantic signal, normalized and explained.

This is a prep scaffold. Final integration depends on M-01 (match engine)
and E-01 (embedding adapter/index).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SemanticSignal:
    """Auxiliary semantic similarity signal.

    This signal is NOT a hiring decision and NOT a calibrated probability.
    It is an explainable auxiliary indicator for M-03.
    """

    raw_similarity: float
    normalized_score: float  # 0..1
    label: str
    explanation: str


def normalize_cosine_similarity(raw_similarity: float) -> float:
    """Normalize cosine similarity from [-1, 1] to [0, 1]."""
    clamped = min(1.0, max(-1.0, raw_similarity))
    return (clamped + 1.0) / 2.0


def build_semantic_signal(
    raw_similarity: float,
    *,
    strong_threshold: float = 0.75,
    moderate_threshold: float = 0.55,
) -> SemanticSignal:
    """Build an auxiliary, explainable semantic signal.

    Args:
        raw_similarity: Cosine similarity, expected in [-1, 1].
        strong_threshold: Normalized threshold for strong alignment.
        moderate_threshold: Normalized threshold for moderate alignment.

    Returns:
        SemanticSignal with normalized score and human-readable explanation.
    """
    if not 0.0 <= moderate_threshold <= strong_threshold <= 1.0:
        raise ValueError("Thresholds must satisfy 0 <= moderate <= strong <= 1")

    normalized = normalize_cosine_similarity(raw_similarity)
    if normalized >= strong_threshold:
        label = "alta"
        detail = "la similitud semántica es alta"
    elif normalized >= moderate_threshold:
        label = "media"
        detail = "la similitud semántica es moderada"
    else:
        label = "baja"
        detail = "la similitud semántica es baja"

    explanation = (
        f"Señal semántica auxiliar ({label}): {detail} "
        f"(coseno={raw_similarity:.3f}, normalizado={normalized:.3f}). "
        "Esta señal no es una decisión automática ni una probabilidad calibrada."
    )
    return SemanticSignal(
        raw_similarity=raw_similarity,
        normalized_score=normalized,
        label=label,
        explanation=explanation,
    )
