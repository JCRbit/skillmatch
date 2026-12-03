"""Build the E-03 experiment pairs from the synthetic dataset and the E-02 gold set (FR-010).

The features are the ones the matching engine can compute for a candidate/vacancy pair, derived
from the *synthetic dataset* rather than from the gold set: the gold label is what the experiment
tries to predict, so it must not be an input. The label is read from the gold set, and a pair the
gold set does not annotate counts as not relevant —that is a limitation, and it is written in the
model card.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from skillmatch.modules.evaluation.ranker import FEATURE_NAMES, FeatureVector, RankerError

SYNTHETIC_VERSION: Final = "v1"
"""Version of the synthetic dataset the features are read from."""


@dataclass(frozen=True)
class ExperimentDataset:
    """The pairs of one experiment, with the versions they came from.

    Attributes:
        synthetic_version: Version of the synthetic dataset.
        gold_version: Version of the gold set.
        vectors: One vector per candidate/vacancy pair.
    """

    synthetic_version: str
    gold_version: str
    vectors: tuple[FeatureVector, ...]


def _load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _skills_by_candidate(candidates: list[dict[str, Any]]) -> dict[str, set[str]]:
    skills: dict[str, set[str]] = {}
    for candidate in candidates:
        candidate_id = str(candidate["candidate_id"])
        skills[candidate_id] = {
            str(skill["canonical_id"]).casefold() for skill in candidate.get("skills", [])
        }
    return skills


def _binary(match: bool) -> float:
    return 1.0 if match else 0.0


def _seniority_fit(candidate: dict[str, Any], vacancy: dict[str, Any]) -> float:
    """Return how far the candidate's experience is from the vacancy's seniority, in [0, 1].

    It is the distance between two ordinals on the same ladder (junior < mid < senior), not a
    boolean, because "a senior applying to a junior role" and "a junior applying to a junior role"
    are not the same pair and a ranker must be able to tell them apart.
    """
    ladder = {"intern": 0, "junior": 1, "mid": 2, "senior": 3}
    vacancy_level = ladder.get(str(vacancy.get("seniority", "")).casefold(), 1)
    years = candidate.get("years_experience", 0)
    years_value = int(years) if isinstance(years, (int, float)) else 0
    candidate_level = 0 if years_value <= 0 else min(3, years_value)
    distance = abs(candidate_level - vacancy_level)
    return 1.0 - min(distance, 3) / 3.0


def _coverage(required: list[str], owned: set[str]) -> float:
    if not required:
        return 1.0
    covered = sum(1 for skill in required if skill.casefold() in owned)
    return covered / len(required)


def build_vectors(data_root: Path) -> ExperimentDataset:
    """Build the feature vectors of the experiment from the repository data.

    Args:
        data_root: Repository ``data`` directory, holding ``synthetic/v1`` and ``evaluation``.

    Returns:
        The dataset, with its two versions.

    Raises:
        RankerError: A required file is missing or the data does not have the expected shape.
    """
    synthetic = data_root / "synthetic" / SYNTHETIC_VERSION
    gold_path = data_root / "evaluation" / "gold_set_v0.json"
    try:
        candidates = _load_json(synthetic / "candidates.json")
        vacancies = _load_json(synthetic / "vacancies.json")
        gold = _load_json(gold_path)
    except FileNotFoundError as exc:
        raise RankerError(f"missing data file: {exc.filename}") from exc
    if not isinstance(gold, dict):  # pragma: no cover - the committed file is an object
        raise RankerError("gold_set_v0.json must hold an object")

    if not isinstance(candidates, list) or not isinstance(vacancies, list):
        raise RankerError("candidates.json and vacancies.json must hold lists")

    skills = _skills_by_candidate(candidates)
    by_candidate = {str(candidate["candidate_id"]): candidate for candidate in candidates}
    labels: dict[tuple[str, str], float] = {}
    for case in gold.get("cases", []):
        query_id = str(case["query_id"])
        for item_id, relevance in case["relevant"].items():
            key = (query_id, str(item_id))
            if key in labels:
                raise RankerError(
                    f"gold set labels the pair {key} twice ({labels[key]} and {relevance}): "
                    "the experiment needs one relevance per pair"
                )
            labels[key] = float(relevance)

    vectors: list[FeatureVector] = []
    for vacancy in vacancies:
        item_id = str(vacancy["vacancy_id"])
        for candidate_id, candidate in by_candidate.items():
            owned = skills.get(candidate_id, set())
            values = (
                _coverage([str(s) for s in vacancy.get("essential_skills", [])], owned),
                _coverage([str(s) for s in vacancy.get("desirable_skills", [])], owned),
                _seniority_fit(candidate, vacancy),
                _binary(
                    str(vacancy.get("location", "")).casefold()
                    == str(candidate.get("location", "")).casefold()
                ),
                _binary(
                    str(vacancy.get("modality", "")).casefold()
                    == str(candidate.get("modality_preference", "")).casefold()
                ),
                _binary(
                    str(vacancy.get("contract_type", "")).casefold()
                    == str(candidate.get("contract_type_preference", "")).casefold()
                ),
            )
            vectors.append(
                FeatureVector(
                    values=values,
                    label=labels.get((candidate_id, item_id), 0.0),
                    query_id=candidate_id,
                    item_id=item_id,
                )
            )

    if not vectors:  # pragma: no cover - the dataset is not empty
        raise RankerError("the dataset produced no pair")
    return ExperimentDataset(
        synthetic_version=SYNTHETIC_VERSION,
        gold_version=str(gold.get("version", "unknown")),
        vectors=tuple(vectors),
    )


def labelled_pairs(dataset: ExperimentDataset) -> list[tuple[str, str, float]]:
    """Return ``(query_id, item_id, label)`` for every annotated pair, for the fingerprint."""
    return sorted(
        (vector.query_id, vector.item_id, vector.label)
        for vector in dataset.vectors
        if vector.label > 0
    )


def feature_matrix(dataset: ExperimentDataset) -> list[tuple[str, float]]:
    """Return the feature names with the mean of their values, for the report."""
    count = len(dataset.vectors)
    return [
        (
            name,
            round(sum(vector.values[index] for vector in dataset.vectors) / count, 6),
        )
        for index, name in enumerate(FEATURE_NAMES)
    ]


__all__: tuple[str, ...] = (
    "SYNTHETIC_VERSION",
    "ExperimentDataset",
    "build_vectors",
    "feature_matrix",
    "labelled_pairs",
)
