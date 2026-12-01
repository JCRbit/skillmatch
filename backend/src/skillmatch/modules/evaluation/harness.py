"""Evaluation harness for matching quality (E-02)."""

from __future__ import annotations

import json
from dataclasses import dataclass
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
