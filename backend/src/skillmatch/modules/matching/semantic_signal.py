"""M-03: auxiliary semantic signal, normalized and explained.

The signal is auxiliary: it never compensates an uncovered essential requirement.
It is not an automatic hiring decision and not a calibrated probability.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

from skillmatch.modules.matching.types import FitCard, FitState


class TextEmbedder(Protocol):
    """Minimal embedder interface used by M-03."""

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text into a dense vector."""


@dataclass(frozen=True)
class SemanticSignal:
    """Auxiliary semantic similarity signal."""

    raw_similarity: float
    normalized_score: float  # 0..1
    label: str
    explanation: str
    blocked_by_essential: bool = False
    effective_score: float = 0.0

    def __post_init__(self) -> None:
        """Keep effective_score consistent for legacy callers."""
        if not self.blocked_by_essential and self.effective_score == 0.0:
            object.__setattr__(self, "effective_score", self.normalized_score)


def normalize_cosine_similarity(raw_similarity: float) -> float:
    """Normalize cosine similarity from [-1, 1] to [0, 1]."""
    clamped = min(1.0, max(-1.0, raw_similarity))
    return (clamped + 1.0) / 2.0


def cosine_similarity(left: list[float], right: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if len(left) != len(right):
        raise ValueError("Vectors must have the same dimensions")
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)


def build_semantic_signal(
    raw_similarity: float,
    *,
    strong_threshold: float = 0.75,
    moderate_threshold: float = 0.55,
    blocked_by_essential: bool = False,
) -> SemanticSignal:
    """Build an auxiliary, explainable semantic signal.

    Args:
        raw_similarity: Cosine similarity, expected in [-1, 1].
        strong_threshold: Normalized threshold for strong alignment.
        moderate_threshold: Normalized threshold for moderate alignment.
        blocked_by_essential: When True, an uncovered essential requirement prevents
            this signal from compensating the fit.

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

    if blocked_by_essential:
        explanation = (
            f"Señal semántica auxiliar ({label}) bloqueada: existe al menos un requisito "
            f"esencial no cubierto, por lo que la señal no compensa el encaje "
            f"(coseno={raw_similarity:.3f}, normalizado={normalized:.3f}). "
            "Esta señal no es una decisión automática ni una probabilidad calibrada."
        )
        return SemanticSignal(
            raw_similarity=raw_similarity,
            normalized_score=normalized,
            label="bloqueada",
            explanation=explanation,
            blocked_by_essential=True,
            effective_score=0.0,
        )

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
        blocked_by_essential=False,
        effective_score=normalized,
    )


def has_uncovered_essential(fit_card: FitCard) -> bool:
    """Return True when an essential requirement is explicitly not covered."""
    return any(r.state == FitState.NOT_COVERED for r in fit_card.essential_results)


def build_match_semantic_signal(
    fit_card: FitCard,
    *,
    candidate_text: str,
    vacancy_text: str,
    embedder: TextEmbedder,
    strong_threshold: float = 0.75,
    moderate_threshold: float = 0.55,
) -> SemanticSignal:
    """Compute M-03 semantic signal using an embedding adapter and M-01 fit card.

    The semantic signal is auxiliary. If any essential requirement is not covered,
    the signal is reported but blocked (effective_score=0.0) so it cannot compensate.
    """
    left = embedder.embed_text(candidate_text)
    right = embedder.embed_text(vacancy_text)
    raw = cosine_similarity(left, right)
    return build_semantic_signal(
        raw,
        strong_threshold=strong_threshold,
        moderate_threshold=moderate_threshold,
        blocked_by_essential=has_uncovered_essential(fit_card),
    )
