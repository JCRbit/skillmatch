"""Counterfactual bias audit helpers for the M-01 fit card engine."""

from __future__ import annotations

from typing import Any

from skillmatch.modules.matching import FitCard


def fit_card_signature(card: FitCard) -> dict[str, Any]:
    """Return decision-relevant output, excluding identity and volatile metadata."""
    return {
        "rule_version": card.rule_version,
        "essential_results": [
            {
                "requirement": result.requirement,
                "kind": result.kind.value,
                "state": result.state.value,
                "source": result.source.value,
            }
            for result in card.essential_results
        ],
        "desirable_results": [
            {
                "requirement": result.requirement,
                "kind": result.kind.value,
                "state": result.state.value,
                "source": result.source.value,
            }
            for result in card.desirable_results
        ],
        "objective_results": [
            {
                "requirement": result.requirement,
                "kind": result.kind.value,
                "state": result.state.value,
                "source": result.source.value,
            }
            for result in card.objective_results
        ],
        "coverage": {
            "numerator": card.coverage_numerator,
            "denominator": card.coverage_denominator,
            "ratio": card.coverage_ratio,
        },
    }


def compare_fit_cards(baseline: FitCard, counterfactual: FitCard) -> dict[str, Any]:
    """Compare two fit cards and report whether their functional outputs match."""
    baseline_signature = fit_card_signature(baseline)
    counterfactual_signature = fit_card_signature(counterfactual)

    return {
        "invariant": baseline_signature == counterfactual_signature,
        "baseline": baseline_signature,
        "counterfactual": counterfactual_signature,
    }
