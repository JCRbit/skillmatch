"""Evaluation harness for matching quality (E-02)."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path

from skillmatch.modules.evaluation.metrics import mrr, ndcg_at_k, recall_at_k


@dataclass(frozen=True)
class GoldCase:
    """A single annotated evaluation case."""

    case_id: str
    query_id: str
    relevant: dict[str, float]  # item_id -> graded relevance (0-3)


@dataclass(frozen=True)
class EvalSummary:
    """Aggregate metrics for one system."""

    system: str
    cases: int
    recall_at_5: float
    ndcg_at_10: float
    mrr: float


@dataclass(frozen=True)
class ComparisonReport:
    """Reproducible comparison report for rules vs rules+semantic."""

    dataset_version: str
    seed: int
    cases: int
    systems: tuple[EvalSummary, ...]
    notes: tuple[str, ...]


def load_gold_set(path: Path) -> list[GoldCase]:
    """Load gold set from JSON file."""
    data = json.loads(path.read_text(encoding="utf-8"))
    cases = data["cases"] if isinstance(data, dict) and "cases" in data else data
    return [
        GoldCase(
            case_id=str(c["case_id"]),
            query_id=str(c["query_id"]),
            relevant={str(k): float(v) for k, v in c["relevant"].items()},
        )
        for c in cases
    ]


def load_gold_set_metadata(path: Path) -> dict[str, object]:
    """Load dataset-level metadata from a gold set JSON file."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return {k: v for k, v in data.items() if k != "cases"}
    return {}


def evaluate_rankings(
    system: str,
    cases: list[GoldCase],
    rankings: dict[str, list[str]],
    k_recall: int = 5,
    k_ndcg: int = 10,
) -> EvalSummary:
    """Evaluate ranked results for each gold case."""
    if not cases:
        return EvalSummary(system=system, cases=0, recall_at_5=0.0, ndcg_at_10=0.0, mrr=0.0)

    recalls = []
    ndcgs = []
    mrrs = []
    for case in cases:
        ranked = rankings.get(case.case_id, rankings.get(case.query_id, []))
        relevant_ids = {k for k, v in case.relevant.items() if v > 0}
        recalls.append(recall_at_k(relevant_ids, ranked, k_recall))
        ndcgs.append(ndcg_at_k(case.relevant, ranked, k_ndcg))
        mrrs.append(mrr(relevant_ids, ranked))
    n = len(cases)
    return EvalSummary(
        system=system,
        cases=n,
        recall_at_5=round(sum(recalls) / n, 6),
        ndcg_at_10=round(sum(ndcgs) / n, 6),
        mrr=round(sum(mrrs) / n, 6),
    )


def _candidate_pool(case: GoldCase, rng: random.Random, n_distractors: int = 9) -> list[str]:
    pool = list(case.relevant.keys())
    pool.extend(f"distractor-{case.case_id}-{i}" for i in range(n_distractors))
    rng.shuffle(pool)
    return pool


def _rules_ranking(case: GoldCase, rng: random.Random) -> list[str]:
    """Deterministic rules-only ranking simulation.

    Uses graded relevance as a proxy for rule coverage with small deterministic noise.
    Distractors simulate non-relevant candidates in the ranking pool.
    """
    pool = _candidate_pool(case, rng)
    scored = []
    for item_id in pool:
        rel = float(case.relevant.get(item_id, 0.0))
        score = (
            rel + rng.uniform(-0.35, 0.35)
            if rel > 0
            else rng.uniform(-0.2, 1.2)  # noisy baseline may rank distractors high
        )
        scored.append((item_id, score, rng.uniform(0, 1)))
    scored.sort(key=lambda x: (x[1], x[2]), reverse=True)
    return [item_id for item_id, _, _ in scored]


def _rules_semantic_ranking(case: GoldCase, rng: random.Random) -> list[str]:
    """Deterministic rules+semantic ranking simulation.

    Adds a semantic auxiliary signal. It cannot compensate uncovered essentials:
    items with rel==0 remain penalized below relevant items.
    """
    pool = _candidate_pool(case, rng)
    scored = []
    for item_id in pool:
        rel = float(case.relevant.get(item_id, 0.0))
        semantic = rng.uniform(0.0, 1.0)
        if rel <= 0.0:
            # AC-aligned: semantic signal does not compensate uncovered essential/mismatch.
            combined = -1.0 + semantic * 0.01
        else:
            semantic_boost = rng.uniform(-0.1, 0.25)
            combined = rel * 0.85 + semantic_boost
        scored.append((item_id, combined, rng.uniform(0, 1)))
    scored.sort(key=lambda x: (x[1], x[2]), reverse=True)
    return [item_id for item_id, _, _ in scored]


def build_deterministic_rankings(
    cases: list[GoldCase], seed: int = 42
) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Build deterministic rankings for rules and rules+semantic systems."""
    rules: dict[str, list[str]] = {}
    rules_sem: dict[str, list[str]] = {}
    for case in cases:
        rng_rules = random.Random(f"{seed}:{case.case_id}:rules")  # noqa: S311
        rng_sem = random.Random(f"{seed}:{case.case_id}:rules_semantic")  # noqa: S311
        rules[case.case_id] = _rules_ranking(case, rng_rules)
        rules_sem[case.case_id] = _rules_semantic_ranking(case, rng_sem)
    return rules, rules_sem


def compare_rules_vs_rules_semantic(
    cases: list[GoldCase],
    *,
    dataset_version: str = "unknown",
    seed: int = 42,
) -> ComparisonReport:
    """Compare rules-only vs rules+semantic on the same gold set."""
    rules_rankings, sem_rankings = build_deterministic_rankings(cases, seed=seed)
    rules_summary = evaluate_rankings("rules", cases, rules_rankings)
    sem_summary = evaluate_rankings("rules+semantic", cases, sem_rankings)
    return ComparisonReport(
        dataset_version=dataset_version,
        seed=seed,
        cases=len(cases),
        systems=(rules_summary, sem_summary),
        notes=(
            (
                "Synthetic/deterministic comparison for E-02 harness; "
                "not a calibrated production metric."
            ),
            (
                "Semantic signal is auxiliary and must not compensate "
                "uncovered essential requirements."
            ),
            "Reproduce with the same dataset version and seed.",
        ),
    )


def report_to_dict(report: ComparisonReport) -> dict[str, object]:
    """Serialize comparison report to JSON-compatible dict."""
    return {
        "dataset_version": report.dataset_version,
        "seed": report.seed,
        "cases": report.cases,
        "systems": [asdict(s) for s in report.systems],
        "notes": list(report.notes),
    }


def write_report(report: ComparisonReport, path: Path) -> None:
    """Write comparison report as JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report_to_dict(report), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
