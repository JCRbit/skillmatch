"""Information retrieval metrics for matching evaluation (E-02)."""

from __future__ import annotations

import math
from collections.abc import Sequence


def recall_at_k(relevant_ids: set[str], ranked_ids: Sequence[str], k: int) -> float:
    """Recall@k: fraction of relevant items found in top-k."""
    if not relevant_ids or k <= 0:
        return 0.0
    top = set(ranked_ids[:k])
    return len(relevant_ids & top) / len(relevant_ids)


def mrr(relevant_ids: set[str], ranked_ids: Sequence[str]) -> float:
    """Mean Reciprocal Rank for a single query."""
    for i, item_id in enumerate(ranked_ids, start=1):
        if item_id in relevant_ids:
            return 1.0 / i
    return 0.0


def ndcg_at_k(relevance_scores: dict[str, float], ranked_ids: Sequence[str], k: int) -> float:
    """NDCG@k with graded relevance scores."""
    if k <= 0:
        return 0.0
    dcg = 0.0
    for i, item_id in enumerate(ranked_ids[:k], start=1):
        rel = float(relevance_scores.get(item_id, 0.0))
        dcg += (2**rel - 1) / math.log2(i + 1)

    ideal_rels = sorted(relevance_scores.values(), reverse=True)[:k]
    idcg = 0.0
    for i, rel in enumerate(ideal_rels, start=1):
        idcg += (2 ** float(rel) - 1) / math.log2(i + 1)
    if idcg == 0.0:
        return 0.0
    return dcg / idcg
