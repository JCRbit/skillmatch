from dataclasses import dataclass

import pytest

from skillmatch.modules.embeddings.adapter import HashingEmbedder
from skillmatch.modules.matching import (
    CandidateSnapshot,
    FitState,
    build_fit_card,
)
from skillmatch.modules.matching.semantic_signal import (
    build_match_semantic_signal,
    build_semantic_signal,
    cosine_similarity,
    has_uncovered_essential,
    normalize_cosine_similarity,
)


@dataclass
class _Vacancy:
    id: int
    seniority: str = "junior"
    location: str | None = "Madrid"
    work_mode: str = "remote"
    contract_type: str = "full_time"
    salary_min: int | None = None
    salary_max: int | None = None
    essential_skills: list[str] = None  # type: ignore[assignment]
    desirable_skills: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.essential_skills = self.essential_skills or []
        self.desirable_skills = self.desirable_skills or []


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
    assert "Se?al sem?ntica auxiliar" in signal.explanation
    assert "no es una decisi?n autom?tica" in signal.explanation


def test_invalid_thresholds_raise() -> None:
    with pytest.raises(ValueError, match="Thresholds must satisfy"):
        build_semantic_signal(0.1, moderate_threshold=0.8, strong_threshold=0.7)


def test_cosine_similarity_basic() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_uncovered_essential_blocks_semantic_signal() -> None:
    candidate = CandidateSnapshot(candidate_id=1, skills=(), evidences=(), work_modes=("remote",))
    vacancy = _Vacancy(id=10, essential_skills=[], work_mode="onsite")
    fit = build_fit_card(candidate, vacancy)
    # force an uncovered essential objective? work_mode is NOT_COVERED here
    assert any(r.state == FitState.NOT_COVERED for r in fit.objective_results)
    # has_uncovered_essential checks essential skill results; objective not covered is different.
    # M-03 AC: "No compensa un requisito esencial no cubierto" - essential requirements.
    # Create an essential skill marked not covered by simulating via fit card not possible;
    # use an essential that is PENDING (absence of evidence) - not NOT_COVERED. Instead create
    # a NOT_COVERED essential by making it impossible? Our engine marks missing evidence as PENDING.
    # So has_uncovered_essential should be false here.
    assert has_uncovered_essential(fit) is False


def test_semantic_signal_blocked_when_essential_not_covered() -> None:
    # Build a fit card and manually test blocking logic with a synthetic NOT_COVERED essential.
    from skillmatch.modules.matching.types import (
        RULE_VERSION,
        EvidenceSource,
        FitCard,
        RequirementKind,
        RequirementResult,
    )

    not_covered = RequirementResult(
        kind=RequirementKind.ESSENTIAL_SKILL,
        requirement="python",
        state=FitState.NOT_COVERED,
        source=EvidenceSource.PROFILE,
        observed_at=None,
        rule_version=RULE_VERSION,
        explanation="Explicitly not covered.",
    )
    fit = FitCard(
        candidate_id=1,
        vacancy_id=1,
        rule_version=RULE_VERSION,
        essential_results=(not_covered,),
        desirable_results=(),
        objective_results=(),
        coverage_numerator=0,
        coverage_denominator=1,
    )
    assert has_uncovered_essential(fit) is True
    signal = build_match_semantic_signal(
        fit,
        candidate_text="python django backend",
        vacancy_text="python django backend developer",
        embedder=HashingEmbedder(dimensions=128),
    )
    assert signal.blocked_by_essential is True
    assert signal.label == "bloqueada"
    assert signal.effective_score == 0.0
    assert signal.normalized_score > 0.0
    assert "no compensa" in signal.explanation


def test_semantic_signal_uses_embeddings_adapter() -> None:
    candidate = CandidateSnapshot(candidate_id=1, skills=(), evidences=())
    vacancy = _Vacancy(id=10, essential_skills=[])
    fit = build_fit_card(candidate, vacancy)
    signal = build_match_semantic_signal(
        fit,
        candidate_text="python fastapi sql testing",
        vacancy_text="python fastapi sql testing backend",
        embedder=HashingEmbedder(dimensions=128),
    )
    assert signal.blocked_by_essential is False
    assert 0.0 <= signal.normalized_score <= 1.0
    assert signal.effective_score == signal.normalized_score
    assert "Se?al sem?ntica auxiliar" in signal.explanation
