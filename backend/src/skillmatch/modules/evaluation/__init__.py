"""Evaluation utilities for matching quality and interview preparation."""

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
from skillmatch.modules.evaluation.prompts import (
    PromptRegistry,
    PromptRegistryError,
    PromptTemplate,
    load_prompt_registry,
)
from skillmatch.modules.evaluation.question_bank import (
    InterviewQuestion,
    QuestionBank,
    QuestionBankError,
    load_question_bank,
)
from skillmatch.modules.evaluation.rubric import (
    FeedbackRubric,
    RubricError,
    load_feedback_rubric,
)

__all__ = [
    "ComparisonReport",
    "EvalSummary",
    "FeedbackRubric",
    "GoldCase",
    "InterviewQuestion",
    "PromptRegistry",
    "PromptRegistryError",
    "PromptTemplate",
    "QuestionBank",
    "QuestionBankError",
    "RubricError",
    "compare_rules_vs_rules_semantic",
    "evaluate_rankings",
    "load_feedback_rubric",
    "load_gold_set",
    "load_gold_set_metadata",
    "load_prompt_registry",
    "load_question_bank",
    "mrr",
    "ndcg_at_k",
    "recall_at_k",
    "report_to_dict",
    "write_report",
]
