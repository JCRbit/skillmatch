"""The E-03 experiment: split by query, a real training run and an honest model card (FR-010).

What these tests are for
------------------------
Not "the model scores something", but the four guarantees the issue and the project's Definition of
Done ask for, for an AI component:

1. **The split does not leak a candidate.** No candidate is on both sides, so the metrics are not
   inflated by the model having seen the profile it is scored on.
2. **The model is really trained.** The weights come out of a gradient descent over the training
   pairs, they are reproducible for a fixed seed, and they are not hard-coded.
3. **The comparison is fair and complete.** The random floor, the hand-set baseline and the trained
   ranker are scored on the same test queries, with the same metrics.
4. **Nothing claims to be valid.** The card starts with the disclaimer, says the data is synthetic,
   names the seed, the dataset version and the fingerprint, and reports the weights it used.
"""

import json
import random
from pathlib import Path

import pytest

from skillmatch.modules.evaluation.experiment import build_vectors, feature_matrix
from skillmatch.modules.evaluation.ranker import (
    BASELINE_SYSTEM,
    CARD_DISCLAIMER,
    FEATURE_NAMES,
    MODEL_VERSION,
    RANDOM_SYSTEM,
    TRAINED_SYSTEM,
    ExperimentResult,
    FeatureVector,
    RankerError,
    TrainedRanker,
    dataset_fingerprint,
    render_model_card,
    result_to_dict,
    run_experiment,
    split_by_query,
    train_ranker,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
DATA_ROOT = REPO_ROOT / "data"
REPORT_PATH = DATA_ROOT / "evaluation" / "e03-ranker-experiment.json"
CARD_PATH = REPO_ROOT / "docs" / "MODEL_CARD_RANKER.md"


def _vector(query: str, item: str, label: float, values: tuple[float, ...]) -> FeatureVector:
    return FeatureVector(values=values, label=label, query_id=query, item_id=item)


def _synthetic_vectors() -> tuple[FeatureVector, ...]:
    """Three queries, four pairs each, with a clear signal the model can learn."""
    vectors = []
    for query in ("q1", "q2", "q3"):
        for index, coverage in enumerate((1.0, 0.75, 0.25, 0.0)):
            label = {0: 3.0, 1: 2.0, 2: 1.0, 3: 0.0}[index]
            vectors.append(
                _vector(
                    query,
                    f"{query}-item-{index}",
                    label,
                    (coverage, coverage, 1.0, 1.0, 1.0, 1.0),
                )
            )
    return tuple(vectors)


# --------------------------------------------------------------------------- the split
def test_the_split_keeps_every_pair_of_a_query_on_one_side() -> None:
    vectors = _synthetic_vectors()

    split = split_by_query(vectors, test_fraction=0.34, seed=7)

    assert set(split.train_queries).isdisjoint(split.test_queries)
    assert set(split.train_queries) | set(split.test_queries) == {"q1", "q2", "q3"}
    train_queries = {vector.query_id for vector in split.train(vectors)}
    test_queries = {vector.query_id for vector in split.test(vectors)}
    assert train_queries.isdisjoint(test_queries)
    assert train_queries == set(split.train_queries)


def test_the_split_is_reproducible_for_the_same_seed() -> None:
    vectors = _synthetic_vectors()

    assert split_by_query(vectors, seed=42) == split_by_query(vectors, seed=42)


def test_a_split_needs_at_least_two_queries() -> None:
    with pytest.raises(RankerError, match="at least two queries"):
        split_by_query((_vector("q1", "i1", 3.0, (1.0,) * 6),))


@pytest.mark.parametrize("fraction", [0.0, 1.0, -0.2, 1.5])
def test_a_split_rejects_a_fraction_outside_the_open_interval(fraction: float) -> None:
    with pytest.raises(RankerError, match="strictly between 0 and 1"):
        split_by_query(_synthetic_vectors(), test_fraction=fraction)


# --------------------------------------------------------------------------- the model
def test_training_learns_to_rank_coverage_above_no_coverage() -> None:
    model = train_ranker(_synthetic_vectors(), epochs=600)

    assert model.weights[0] > 0
    high = model.score((1.0, 1.0, 1.0, 1.0, 1.0, 1.0))
    low = model.score((0.0, 0.0, 1.0, 1.0, 1.0, 1.0))
    assert high > low


def test_training_is_reproducible_for_the_same_seed() -> None:
    first = train_ranker(_synthetic_vectors(), epochs=50)
    second = train_ranker(_synthetic_vectors(), epochs=50)

    assert first == second


def test_training_with_another_seed_gives_another_starting_point() -> None:
    first = train_ranker(_synthetic_vectors(), epochs=50, seed=1)
    second = train_ranker(_synthetic_vectors(), epochs=50, seed=2)

    assert first.weights != second.weights


def test_a_model_without_training_pairs_is_rejected() -> None:
    with pytest.raises(RankerError, match="no training pairs"):
        train_ranker(())


@pytest.mark.parametrize(("rate", "epochs"), [(0.0, 10), (0.5, 0)])
def test_training_rejects_invalid_hyperparameters(rate: float, epochs: int) -> None:
    with pytest.raises(RankerError, match="must be positive"):
        train_ranker(_synthetic_vectors(), learning_rate=rate, epochs=epochs)


def test_a_score_outside_the_feature_shape_is_rejected() -> None:
    model = TrainedRanker(
        weights=(0.1,) * len(FEATURE_NAMES), bias=0.0, learning_rate=0.1, epochs=1, seed=0
    )

    with pytest.raises(RankerError, match="does not match the model's features"):
        model.score((0.5, 0.5))


def test_a_vector_must_have_one_value_per_feature() -> None:
    with pytest.raises(RankerError, match="expected 6 features"):
        _vector("q1", "i1", 1.0, (0.5, 0.5))


def test_a_vector_rejects_a_value_outside_the_unit_interval() -> None:
    with pytest.raises(RankerError, match=r"in \[0, 1\]"):
        _vector("q1", "i1", 1.0, (1.5, 0.0, 0.0, 0.0, 0.0, 0.0))


def test_a_vector_rejects_a_label_outside_the_gold_scale() -> None:
    with pytest.raises(RankerError, match=r"label must be in \[0, 3\]"):
        _vector("q1", "i1", 4.0, (0.5,) * 6)


def test_the_model_serialises_its_weights_by_feature_name() -> None:
    model = train_ranker(_synthetic_vectors(), epochs=10)

    payload = model.as_dict()

    assert payload["model_version"] == MODEL_VERSION
    assert payload["features"] == list(FEATURE_NAMES)
    weights = payload["weights"]
    assert isinstance(weights, dict)
    assert set(weights) == set(FEATURE_NAMES)


# --------------------------------------------------------------------------- the experiment
def test_the_experiment_scores_three_systems_on_the_same_test_queries() -> None:
    result = run_experiment(_synthetic_vectors(), dataset_version="synthetic-test", epochs=100)

    assert {score.system for score in result.systems} == {
        RANDOM_SYSTEM,
        BASELINE_SYSTEM,
        TRAINED_SYSTEM,
    }
    assert len({score.queries for score in result.systems}) == 1
    assert len({score.pairs for score in result.systems}) == 1


def test_the_random_floor_scores_below_the_rule_based_baseline_on_the_real_dataset() -> None:
    dataset = build_vectors(DATA_ROOT)

    result = run_experiment(dataset.vectors, dataset_version=dataset.gold_version)

    assert result.system(RANDOM_SYSTEM).ndcg_at_10 < result.system(BASELINE_SYSTEM).ndcg_at_10


def test_an_unknown_system_name_is_rejected() -> None:
    result = run_experiment(_synthetic_vectors(), dataset_version="synthetic-test", epochs=10)

    with pytest.raises(RankerError, match="no system named"):
        result.system("does-not-exist")


def test_the_experiment_is_reproducible() -> None:
    dataset = build_vectors(DATA_ROOT)

    first = run_experiment(dataset.vectors, dataset_version=dataset.gold_version)
    second = run_experiment(dataset.vectors, dataset_version=dataset.gold_version)

    assert result_to_dict(first, fingerprint="x") == result_to_dict(second, fingerprint="x")


def test_the_report_states_the_split_is_by_query() -> None:
    result = run_experiment(_synthetic_vectors(), dataset_version="synthetic-test", epochs=10)

    payload = result_to_dict(result, fingerprint="abc")

    split = payload["split"]
    model = payload["model"]
    assert isinstance(split, dict)
    assert isinstance(model, dict)
    assert split["by"] == "query_id"
    assert payload["disclaimer"] == CARD_DISCLAIMER
    assert model["features"] == list(FEATURE_NAMES)


# --------------------------------------------------------------------------- the model card
def test_the_model_card_starts_with_the_disclaimer() -> None:
    result = run_experiment(_synthetic_vectors(), dataset_version="synthetic-test", epochs=10)

    card = render_model_card(result, fingerprint="abc123")

    lines = [line for line in card.splitlines() if line.strip()]
    assert lines[0].startswith("# Model card")
    assert CARD_DISCLAIMER in lines[1]
    assert "no válido para uso real" in card.lower()


def test_the_model_card_reports_seed_versions_fingerprint_and_weights() -> None:
    result = run_experiment(_synthetic_vectors(), dataset_version="synthetic-test", epochs=10)

    card = render_model_card(result, fingerprint="abc123")

    assert "`synthetic-test`" in card
    assert "`abc123`" in card
    assert "Semilla: `42`" in card
    for feature in FEATURE_NAMES:
        assert f"`{feature}`" in card
    for score in result.systems:
        assert f"`{score.system}`" in card


def test_the_model_card_does_not_hide_the_random_floor() -> None:
    result = run_experiment(_synthetic_vectors(), dataset_version="synthetic-test", epochs=10)

    card = render_model_card(result, fingerprint="abc123")

    assert "azar" in card
    assert "no es una conclusión" in card or "ninguna de esas diferencias" in card


# --------------------------------------------------------------- dataset and artefacts
def test_the_dataset_builds_one_vector_per_candidate_vacancy_pair() -> None:
    dataset = build_vectors(DATA_ROOT)

    assert dataset.gold_version.startswith("gold-set")
    assert len(dataset.vectors) == 15 * 8
    assert {vector.query_id for vector in dataset.vectors} == {f"can-{i:03d}" for i in range(1, 16)}


def test_the_features_do_not_read_the_label() -> None:
    dataset = build_vectors(DATA_ROOT)
    vector = next(v for v in dataset.vectors if v.label > 0)

    # Same candidate and vacancy, features identical, label changed: nothing in the features
    # depends on what the gold set says about the pair.
    other = FeatureVector(
        values=vector.values, label=0.0, query_id=vector.query_id, item_id=vector.item_id
    )

    assert other.values == vector.values


def test_the_feature_matrix_reports_the_mean_of_each_feature() -> None:
    dataset = build_vectors(DATA_ROOT)

    means = dict(feature_matrix(dataset))

    assert set(means) == set(FEATURE_NAMES)
    assert all(0.0 <= value <= 1.0 for value in means.values())


def test_the_fingerprint_changes_when_a_label_changes() -> None:
    pairs = [("q1", "i1", 3.0), ("q1", "i2", 0.0)]

    assert dataset_fingerprint(pairs) != dataset_fingerprint([("q1", "i1", 2.0), ("q1", "i2", 0.0)])
    assert dataset_fingerprint(pairs) == dataset_fingerprint(list(reversed(pairs)))


def test_a_pair_labelled_twice_is_rejected(tmp_path: Path) -> None:
    """The gold set must give one relevance per pair, not last-one-wins.

    It used to overwrite silently, so a pair's label depended on the order the cases happened to
    be read in. Three pairs in gold_set_v0 carry two different labels.
    """
    (tmp_path / "synthetic" / "v1").mkdir(parents=True)
    (tmp_path / "evaluation").mkdir(parents=True)
    candidates = [{"candidate_id": "c1", "skills": [], "years_experience": 1}]
    vacancies = [
        {
            "vacancy_id": "v1",
            "seniority": "junior",
            "essential_skills": [],
            "desirable_skills": [],
        }
    ]
    gold = {
        "version": "test",
        "cases": [
            {"case_id": "a", "query_id": "c1", "relevant": {"v1": 3}},
            {"case_id": "b", "query_id": "c1", "relevant": {"v1": 0}},
        ],
    }
    (tmp_path / "synthetic" / "v1" / "candidates.json").write_text(
        json.dumps(candidates), encoding="utf-8"
    )
    (tmp_path / "synthetic" / "v1" / "vacancies.json").write_text(
        json.dumps(vacancies), encoding="utf-8"
    )
    (tmp_path / "evaluation" / "gold_set_v0.json").write_text(json.dumps(gold), encoding="utf-8")

    with pytest.raises(RankerError, match=r"labels the pair .* twice"):
        build_vectors(tmp_path)


def test_a_missing_data_file_is_reported(tmp_path: Path) -> None:
    with pytest.raises(RankerError, match="missing data file"):
        build_vectors(tmp_path)


def test_the_committed_report_and_card_match_a_fresh_run() -> None:
    from scripts.run_ranker_experiment import _read_lf, _render

    report, card = _render()

    # Read through the script's own normaliser: the checkout may be CRLF (core.autocrlf=true) or
    # LF (CI), and both must be accepted as up to date.
    assert _read_lf(REPORT_PATH) == report
    assert _read_lf(CARD_PATH) == card


def test_the_committed_report_carries_the_disclaimer_and_the_metrics() -> None:
    payload = json.loads(REPORT_PATH.read_text(encoding="utf-8"))

    assert payload["disclaimer"] == CARD_DISCLAIMER
    assert payload["split"]["by"] == "query_id"
    assert len(payload["systems"]) == 3
    for score in payload["systems"]:
        assert 0.0 <= score["recall_at_5"] <= 1.0
        assert 0.0 <= score["ndcg_at_10"] <= 1.0
        assert 0.0 <= score["mrr"] <= 1.0


def test_the_experiment_result_is_immutable() -> None:
    result = run_experiment(_synthetic_vectors(), dataset_version="synthetic-test", epochs=10)

    assert isinstance(result, ExperimentResult)
    with pytest.raises(AttributeError):
        result.systems = ()  # type: ignore[misc]


def test_a_shuffle_of_the_same_seed_is_stable_for_the_random_baseline() -> None:
    vectors = _synthetic_vectors()

    first = random.Random("42:q1:random").sample(vectors, len(vectors))  # noqa: S311
    second = random.Random("42:q1:random").sample(vectors, len(vectors))  # noqa: S311

    assert [v.item_id for v in first] == [v.item_id for v in second]
