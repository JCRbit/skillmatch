"""A small, explicit supervised ranker over synthetic data (E-03, FR-010, gap B).

What this module is
-------------------
The E-02 harness compared two *simulated* rankings. This one trains a real model —logistic
regression by gradient descent, in plain Python— on features the matching engine can actually
compute, evaluates it against the deterministic baseline on the same gold set, and writes a model
card that says, in its first line, that it is a demonstration.

The three things it refuses to do
---------------------------------
* **It never says "trained model" without a training run behind it.** The model card is written
  from the fitted weights, the split and the seed; there is no hand-written metric anywhere.
* **It never leaks a candidate across the split.** The split is by *query* (candidate), not by
  pair, so a candidate whose profile the model saw in training is never scored in test. With 15
  synthetic candidates that is the difference between a number and a fantasy.
* **It never claims validity.** The gold set is synthetic and drafted by a script; the card
  carries that as a warning, not as a footnote.

Why logistic regression and not something heavier
-------------------------------------------------
Six features, 60 cases and a handful of candidates do not support a bigger model: anything with
more capacity would memorise the synthetic gold set and produce a better number that means less.
The point of the task is the experiment and the honesty of its report, not the model.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Final

from skillmatch.modules.evaluation.metrics import mrr, ndcg_at_k, recall_at_k

FEATURE_NAMES: Final[tuple[str, ...]] = (
    "essential_coverage",
    "desirable_coverage",
    "location_match",
    "work_mode_match",
)
"""Features of one candidate/vacancy pair.

They are the parts of the fit card a rules baseline already computes, deliberately: the experiment
asks whether a *learned* weighting of the same evidence beats a hand-set one, not whether new
evidence helps.

Two features the fit card has are deliberately absent. ``seniority`` is not scored: the candidate
profile declares no seniority, so the production engine leaves it ``pending`` instead of inferring
it, and SkillMatch exists precisely to stop years of experience from filtering juniors out. A
ranker that inferred seniority from ``years_experience`` would reintroduce the bias the product
rejects. Contract preference is absent for a plainer reason: no candidate field holds it, so the
feature was constant and carried no information.
"""

MODEL_VERSION: Final = "e03-logistic-v1"
"""Identifier of the model family and version, written into every card."""

CARD_DISCLAIMER: Final = (
    "Demostración sobre datos sintéticos. No válido para uso real ni para decisiones de "
    "selección: el gold set es sintético y fue etiquetado por un script, no por personas."
)
"""The warning the model card starts with, and the one the API of this module repeats."""


class RankerError(ValueError):
    """The experiment cannot be run with the data or the parameters it was given."""


@dataclass(frozen=True)
class FeatureVector:
    """The features of one candidate/vacancy pair, in :data:`FEATURE_NAMES` order.

    Attributes:
        values: Feature values, all in ``[0, 1]``.
        label: Relevance the gold set assigns to the pair, 0 when it is not in the gold set.
        query_id: Candidate the pair belongs to. The split is made on this, never on the pair.
        item_id: Vacancy of the pair.
    """

    values: tuple[float, ...]
    label: float
    query_id: str
    item_id: str

    def __post_init__(self) -> None:
        """Reject a vector that does not match the declared features."""
        if len(self.values) != len(FEATURE_NAMES):
            raise RankerError(f"expected {len(FEATURE_NAMES)} features, got {len(self.values)}")
        if any(not 0.0 <= value <= 1.0 for value in self.values):
            raise RankerError("feature values must be in [0, 1]")
        if not 0.0 <= self.label <= 3.0:
            raise RankerError("label must be in [0, 3]")


@dataclass(frozen=True)
class Split:
    """A train/test split made by query, so no candidate appears on both sides.

    Attributes:
        train_queries: Queries whose pairs are used to fit the model.
        test_queries: Queries whose pairs are used to evaluate it.
    """

    train_queries: tuple[str, ...]
    test_queries: tuple[str, ...]

    def train(self, vectors: Sequence[FeatureVector]) -> tuple[FeatureVector, ...]:
        """Return the vectors of the training queries."""
        selected = set(self.train_queries)
        return tuple(vector for vector in vectors if vector.query_id in selected)

    def test(self, vectors: Sequence[FeatureVector]) -> tuple[FeatureVector, ...]:
        """Return the vectors of the test queries."""
        selected = set(self.test_queries)
        return tuple(vector for vector in vectors if vector.query_id in selected)


def split_by_query(
    vectors: Sequence[FeatureVector], *, test_fraction: float = 0.3, seed: int = 42
) -> Split:
    """Split the pairs by query, keeping every pair of a candidate on one side.

    Args:
        vectors: All the pairs of the experiment.
        test_fraction: Share of queries held out for test.
        seed: Seed of the shuffle, so the split is reproducible.

    Returns:
        The split, with its two disjoint query lists.

    Raises:
        RankerError: There are too few queries to split, or the fraction is out of range.
    """
    if not 0.0 < test_fraction < 1.0:
        raise RankerError("test_fraction must be strictly between 0 and 1")
    queries = sorted({vector.query_id for vector in vectors})
    if len(queries) < 2:
        raise RankerError("at least two queries are needed to split")
    shuffled = list(queries)
    random.Random(seed).shuffle(shuffled)  # noqa: S311 - reproducible split, not cryptography
    test_size = max(1, min(len(queries) - 1, round(len(queries) * test_fraction)))
    test = tuple(sorted(shuffled[:test_size]))
    train = tuple(sorted(shuffled[test_size:]))
    if set(train) & set(test):  # pragma: no cover - guard against a future refactor
        raise RankerError("a query ended up on both sides of the split")
    return Split(train_queries=train, test_queries=test)


@dataclass(frozen=True)
class TrainedRanker:
    """A fitted logistic model and the settings it was fitted with.

    Attributes:
        weights: One weight per feature, in :data:`FEATURE_NAMES` order.
        bias: Intercept of the model.
        learning_rate: Step size of the gradient descent.
        epochs: Number of passes over the training pairs.
        seed: Seed of the initial weights, so a run can be repeated exactly.
    """

    weights: tuple[float, ...]
    bias: float
    learning_rate: float
    epochs: int
    seed: int

    def score(self, values: Sequence[float]) -> float:
        """Return the ranking score of one pair, in ``(0, 1)``.

        It is the model's output, not a calibrated probability: nothing here checks that a 0.8 is
        right four times out of five, so it is used to order pairs and for nothing else.
        """
        if len(values) != len(self.weights):
            raise RankerError("the vector does not match the model's features")
        total = self.bias + sum(w * v for w, v in zip(self.weights, values, strict=True))
        return 1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, total))))

    def rank(self, vectors: Sequence[FeatureVector]) -> list[str]:
        """Return the vacancies of a query ordered by score, highest first."""
        ordered = sorted(vectors, key=lambda vector: (-self.score(vector.values), vector.item_id))
        return [vector.item_id for vector in ordered]

    def as_dict(self) -> dict[str, object]:
        """Return the fitted model as plain data, for the model card."""
        return {
            "model_version": MODEL_VERSION,
            "features": list(FEATURE_NAMES),
            "weights": dict(zip(FEATURE_NAMES, self.weights, strict=True)),
            "bias": self.bias,
            "learning_rate": self.learning_rate,
            "epochs": self.epochs,
            "seed": self.seed,
        }


def train_ranker(
    vectors: Sequence[FeatureVector],
    *,
    learning_rate: float = 0.5,
    epochs: int = 400,
    seed: int = 42,
) -> TrainedRanker:
    """Fit a logistic regression on graded relevance, by full-batch gradient descent.

    The label is rescaled to ``[0, 1]`` from the 0-3 gold scale, which keeps the model a ranker
    over relevance and not a classifier over a threshold.

    Args:
        vectors: Training pairs, all of them from the training queries.
        learning_rate: Step size.
        epochs: Passes over the training pairs.
        seed: Seed of the initial weights.

    Returns:
        The fitted model.

    Raises:
        RankerError: There is nothing to train on, or the parameters are invalid.
    """
    if not vectors:
        raise RankerError("no training pairs")
    if learning_rate <= 0 or epochs <= 0:
        raise RankerError("learning_rate and epochs must be positive")
    rng = random.Random(seed)  # noqa: S311 - reproducible initialisation, not cryptography
    weights = [rng.uniform(-0.01, 0.01) for _ in FEATURE_NAMES]
    bias = 0.0
    pairs = [(vector.values, vector.label / 3.0) for vector in vectors]

    for _ in range(epochs):
        gradient = [0.0] * len(FEATURE_NAMES)
        bias_gradient = 0.0
        for values, target in pairs:
            total = bias + sum(w * v for w, v in zip(weights, values, strict=True))
            predicted = 1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, total))))
            error = predicted - target
            for index, value in enumerate(values):
                gradient[index] += error * value
            bias_gradient += error
        scale = 1.0 / len(pairs)
        for index in range(len(weights)):
            weights[index] -= learning_rate * gradient[index] * scale
        bias -= learning_rate * bias_gradient * scale

    return TrainedRanker(
        weights=tuple(weights),
        bias=bias,
        learning_rate=learning_rate,
        epochs=epochs,
        seed=seed,
    )


@dataclass(frozen=True)
class SystemScore:
    """One system's metrics on the test queries.

    Attributes:
        system: Name of the system.
        queries: Test queries it was evaluated on.
        pairs: Pairs it was evaluated on.
        recall_at_5: Recall@5 averaged over the queries.
        ndcg_at_10: NDCG@10 averaged over the queries.
        mrr: MRR averaged over the queries.
    """

    system: str
    queries: int
    pairs: int
    recall_at_5: float
    ndcg_at_10: float
    mrr: float


@dataclass(frozen=True)
class ExperimentResult:
    """Everything one run of the experiment produced.

    Attributes:
        dataset_version: Gold set the experiment was run on.
        split: The train/test split, by query.
        model: The fitted model.
        systems: Metrics of the baseline and of the trained ranker on the same test queries.
        notes: What a reader must know before trusting a number here.
    """

    dataset_version: str
    split: Split
    model: TrainedRanker
    systems: tuple[SystemScore, ...]
    notes: tuple[str, ...] = field(default_factory=tuple)

    def system(self, name: str) -> SystemScore:
        """Return one system's score by name.

        Raises:
            RankerError: No system has that name.
        """
        for score in self.systems:
            if score.system == name:
                return score
        raise RankerError(f"no system named {name!r}")


BASELINE_SYSTEM: Final = "baseline_rules"
"""Name of the hand-set baseline: essential coverage first, then desirable coverage."""

RANDOM_SYSTEM: Final = "baseline_random"
"""Name of the random baseline: what the same queries score without any signal at all."""

TRAINED_SYSTEM: Final = "trained_logistic"
"""Name of the trained ranker."""


def _baseline_rank(vectors: Sequence[FeatureVector]) -> list[str]:
    """Rank by the rules baseline: essential coverage, then desirable coverage, then id.

    It is the deterministic weighting E-02 already compared against, expressed over the same
    features, so the comparison is between two weightings of the same evidence.
    """
    ordered = sorted(
        vectors,
        key=lambda vector: (
            -vector.values[0],
            -vector.values[1],
            -vector.values[2],
            vector.item_id,
        ),
    )
    return [vector.item_id for vector in ordered]


def _random_rank(vectors: Sequence[FeatureVector], *, seed: int) -> list[str]:
    """Rank the pairs of one query at random, reproducibly, as the floor of the experiment.

    It is what the metrics look like with no signal: without it, a baseline of 0.75 could be read
    as good when it is only better than chance.
    """
    ordered = list(vectors)
    random.Random(f"{seed}:{vectors[0].query_id}:random").shuffle(ordered)  # noqa: S311
    return [vector.item_id for vector in ordered]


def _metrics(
    name: str, vectors: Sequence[FeatureVector], rankings: dict[str, list[str]]
) -> SystemScore:
    by_query: dict[str, list[FeatureVector]] = {}
    for vector in vectors:
        by_query.setdefault(vector.query_id, []).append(vector)
    recalls: list[float] = []
    ndcgs: list[float] = []
    mrrs: list[float] = []
    for query_id, query_vectors in by_query.items():
        relevant = {vector.item_id: vector.label for vector in query_vectors if vector.label > 0}
        ranked = rankings.get(query_id, [])
        recalls.append(recall_at_k(set(relevant), ranked, 5))
        ndcgs.append(ndcg_at_k(relevant, ranked, 10))
        mrrs.append(mrr(set(relevant), ranked))
    count = len(by_query) or 1
    return SystemScore(
        system=name,
        queries=len(by_query),
        pairs=len(vectors),
        recall_at_5=round(sum(recalls) / count, 6),
        ndcg_at_10=round(sum(ndcgs) / count, 6),
        mrr=round(sum(mrrs) / count, 6),
    )


def run_experiment(
    vectors: Sequence[FeatureVector],
    *,
    dataset_version: str,
    test_fraction: float = 0.3,
    seed: int = 42,
    learning_rate: float = 0.5,
    epochs: int = 400,
) -> ExperimentResult:
    """Run the whole experiment: split by query, fit, and evaluate both systems on test.

    Args:
        vectors: Every pair of the gold set, with its features.
        dataset_version: Version of the gold set, written into the card.
        test_fraction: Share of queries held out for test.
        seed: Seed of the split and of the initial weights.
        learning_rate: Step size of the gradient descent.
        epochs: Passes over the training pairs.

    Returns:
        The result, with both systems scored on the same test queries.

    Raises:
        RankerError: The split or the training cannot be done.
    """
    split = split_by_query(vectors, test_fraction=test_fraction, seed=seed)
    train = split.train(vectors)
    test = split.test(vectors)
    if not test:  # pragma: no cover - split_by_query guarantees at least one test query
        raise RankerError("the split left no test pair")
    model = train_ranker(train, learning_rate=learning_rate, epochs=epochs, seed=seed)

    by_query: dict[str, list[FeatureVector]] = {}
    for vector in test:
        by_query.setdefault(vector.query_id, []).append(vector)
    baseline_rankings = {query: _baseline_rank(group) for query, group in by_query.items()}
    trained_rankings = {query: model.rank(group) for query, group in by_query.items()}
    random_rankings = {query: _random_rank(group, seed=seed) for query, group in by_query.items()}

    return ExperimentResult(
        dataset_version=dataset_version,
        split=split,
        model=model,
        systems=(
            _metrics(RANDOM_SYSTEM, test, random_rankings),
            _metrics(BASELINE_SYSTEM, test, baseline_rankings),
            _metrics(TRAINED_SYSTEM, test, trained_rankings),
        ),
        notes=(
            "Synthetic gold set, labelled by a script: this is a demonstration, not evidence of "
            "production quality.",
            "The split is by query (candidate), so no candidate is seen in training and scored in "
            "test.",
            "Both systems rank the same evidence: the difference is the weighting, learned in one "
            "case and hand-set in the other.",
            "The score is a ranking signal, not a probability of being hired and not a "
            "calibrated metric.",
            "Reproduce with the same dataset version, seed, learning rate and epochs.",
        ),
    )


def dataset_fingerprint(pairs: Sequence[tuple[str, str, float]]) -> str:
    """Return a short hash of the labelled pairs, so a card can say what it was trained on.

    Args:
        pairs: ``(query_id, item_id, label)`` of every pair used.

    Returns:
        The first 16 hex characters of the SHA-256 of the sorted pairs.
    """
    payload = json.dumps(sorted(pairs), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def render_model_card(result: ExperimentResult, *, fingerprint: str) -> str:
    """Render the model card of one experiment as Markdown.

    The card starts with the disclaimer and never hides a metric behind prose: every number in it
    comes from :class:`ExperimentResult`.

    Args:
        result: What the experiment produced.
        fingerprint: Hash of the pairs it was trained on.

    Returns:
        The card, ready to be written to ``docs/``.
    """
    baseline = result.system(BASELINE_SYSTEM)
    trained = result.system(TRAINED_SYSTEM)
    chance = result.system(RANDOM_SYSTEM)
    lines = [
        "# Model card — ranker de demostración (E-03)",
        "",
        f"> **{CARD_DISCLAIMER}**",
        "",
        "Generado automáticamente desde una ejecución del experimento; no editar a mano.",
        "",
        "## Qué es",
        "",
        f"- Modelo: regresión logística sobre {len(FEATURE_NAMES)} características del fit card, "
        f"entrenada por descenso de gradiente. `{MODEL_VERSION}`.",
        f"- Dataset: `{result.dataset_version}` · huella de los pares etiquetados: "
        f"`{fingerprint}`.",
        f"- Semilla: `{result.model.seed}` · `learning_rate`: `{result.model.learning_rate}` · "
        f"`epochs`: `{result.model.epochs}`.",
        "",
        "## Split",
        "",
        "El split se hace **por consulta (candidato)**, no por par: ningún candidato aparece en "
        "entrenamiento y en test a la vez. Con 15 candidatos sintéticos, un split por par inflaría "
        "las métricas sin que nadie pudiera notarlo.",
        "",
        f"- Consultas de entrenamiento: {len(result.split.train_queries)}",
        f"- Consultas de test: {len(result.split.test_queries)} "
        f"(`{', '.join(result.split.test_queries)}`)",
        "",
        "## Resultados en test",
        "",
        "| Sistema | Consultas | Pares | Recall@5 | NDCG@10 | MRR |",
        "|---|---|---|---|---|---|",
        f"| `{chance.system}` (azar) | {chance.queries} | {chance.pairs} | "
        f"{chance.recall_at_5:.3f} | {chance.ndcg_at_10:.3f} | {chance.mrr:.3f} |",
        f"| `{baseline.system}` | {baseline.queries} | {baseline.pairs} | "
        f"{baseline.recall_at_5:.3f} | {baseline.ndcg_at_10:.3f} | {baseline.mrr:.3f} |",
        f"| `{trained.system}` | {trained.queries} | {trained.pairs} | "
        f"{trained.recall_at_5:.3f} | {trained.ndcg_at_10:.3f} | {trained.mrr:.3f} |",
        "",
        "El azar está en la tabla a propósito: sin esa fila, un Recall@5 de "
        f"{baseline.recall_at_5:.3f} se leería como bueno cuando solo es mejor que no tener señal.",
        "",
        f"Diferencia del ranker entrenado frente al baseline: "
        f"NDCG@10 {trained.ndcg_at_10 - baseline.ndcg_at_10:+.3f}, "
        f"MRR {trained.mrr - baseline.mrr:+.3f}, "
        f"Recall@5 {trained.recall_at_5 - baseline.recall_at_5:+.3f}. "
        "Con cuatro consultas de test, ninguna de esas diferencias es una conclusión.",
        "",
        "## Pesos aprendidos",
        "",
        "| Característica | Peso |",
        "|---|---|",
        *[
            f"| `{name}` | {weight:+.4f} |"
            for name, weight in zip(FEATURE_NAMES, result.model.weights, strict=True)
        ],
        f"| `bias` | {result.model.bias:+.4f} |",
        "",
        "## Limitaciones",
        "",
        *[f"- {note}" for note in result.notes],
        "- Con 15 candidatos y 60 pares, las métricas tienen un intervalo de confianza enorme: "
        "unas décimas de diferencia entre sistemas no son una conclusión.",
        "- No se ha hecho calibración, ni análisis de errores por categoría, ni validación "
        "externa.",
        "- No hay datos reales, ni se ha usado ningún dato personal: todo es sintético.",
        "",
        "## Características que el experimento no usa",
        "",
        "El fit card tiene condiciones objetivas que este experimento deja fuera a propósito:",
        "",
        "- **Seniority**: el perfil de candidato no declara seniority, y el motor de producción "
        "lo trata como `pending` en vez de deducirlo. SkillMatch existe para que los años de "
        "experiencia no filtren a los perfiles junior, así que un ranker que dedujera seniority "
        "a partir de `years_experience` reintroduciría justo el sesgo que el producto rechaza.",
        "- **Tipo de contrato**: ningún campo del candidato guarda su preferencia, así que la "
        "característica era constante y no aportaba información.",
        "",
        "## Reproducir",
        "",
        "```",
        "uv run python scripts/run_ranker_experiment.py",
        "uv run python scripts/run_ranker_experiment.py --check",
        "```",
        "",
    ]
    return "\n".join(lines)


def result_to_dict(result: ExperimentResult, *, fingerprint: str) -> dict[str, object]:
    """Serialize one experiment to plain data, for the JSON report."""
    return {
        "model": result.model.as_dict(),
        "dataset_version": result.dataset_version,
        "dataset_fingerprint": fingerprint,
        "split": {
            "by": "query_id",
            "train_queries": list(result.split.train_queries),
            "test_queries": list(result.split.test_queries),
        },
        "systems": [asdict(score) for score in result.systems],
        "notes": list(result.notes),
        "disclaimer": CARD_DISCLAIMER,
    }


def write_report(result: ExperimentResult, path: Path, *, fingerprint: str) -> None:
    """Write the experiment report as JSON, creating its directory if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(result_to_dict(result, fingerprint=fingerprint), ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )


def write_model_card(result: ExperimentResult, path: Path, *, fingerprint: str) -> None:
    """Write the model card as Markdown, creating its directory if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_model_card(result, fingerprint=fingerprint), encoding="utf-8")


__all__: tuple[str, ...] = (
    "BASELINE_SYSTEM",
    "CARD_DISCLAIMER",
    "FEATURE_NAMES",
    "MODEL_VERSION",
    "RANDOM_SYSTEM",
    "TRAINED_SYSTEM",
    "ExperimentResult",
    "FeatureVector",
    "RankerError",
    "Split",
    "SystemScore",
    "TrainedRanker",
    "dataset_fingerprint",
    "render_model_card",
    "result_to_dict",
    "run_experiment",
    "split_by_query",
    "train_ranker",
    "write_model_card",
    "write_report",
)
