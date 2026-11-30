import pytest

from skillmatch.modules.matching.semantic_signal import (
    build_semantic_signal,
    normalize_cosine_similarity,
)


def test_normalize_cosine_similarity_clamps_and_scales() -> None:
    assert normalize_cosine_similarity(-1.0) == 0.0
    assert normalize_cosine_similarity(0.0) == 0.5
    assert normalize_cosine_similarity(1.0) == 1.0
    assert normalize_cosine_similarity(2.0) == 1.0
    assert normalize_cosine_similarity(-2.0) == 0.0


def test_build_semantic_signal_labels() -> None:
    high = build_semantic_signal(0.8)
    mid = build_semantic_signal(0.2)
    low = build_semantic_signal(-0.5)
    assert high.label == "alta"
    assert mid.label == "media"
    assert low.label == "baja"


def test_semantic_signal_has_explanation_and_disclaimer() -> None:
    signal = build_semantic_signal(0.6)
    assert "Señal semántica auxiliar" in signal.explanation
    assert "no es una decisión automática" in signal.explanation


def test_invalid_thresholds_raise() -> None:
    with pytest.raises(ValueError, match="Thresholds must satisfy"):
        build_semantic_signal(0.1, moderate_threshold=0.8, strong_threshold=0.7)
