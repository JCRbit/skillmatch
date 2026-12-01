"""Evaluation utilities for matching quality (E-02)."""

from skillmatch.modules.evaluation.harness import (
    ComparisonReport,
    EvalSummary,
    GoldCase,
    compare_rules_vs_rules_semantic,
    evaluate_rankings,
    load_gold_set,
    load_gold_set_metadata,
    report_to_dict,
    write_report,
)
from skillmatch.modules.evaluation.metrics import mrr, ndcg_at_k, recall_at_k

__all__ = [
    "ComparisonReport",
    "EvalSummary",
    "GoldCase",
    "compare_rules_vs_rules_semantic",
    "evaluate_rankings",
    "load_gold_set",
    "load_gold_set_metadata",
    "mrr",
    "ndcg_at_k",
    "recall_at_k",
    "report_to_dict",
    "write_report",
]
