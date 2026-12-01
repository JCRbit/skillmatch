import json
from pathlib import Path

from skillmatch.modules.evaluation.harness import (
    compare_rules_vs_rules_semantic,
    evaluate_rankings,
    load_gold_set,
    report_to_dict,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
GOLD_SET = REPO_ROOT / "data/evaluation/gold_set_v0.json"


def test_load_and_evaluate_gold_set(tmp_path: Path) -> None:
    gold = {
        "version": "test",
        "cases": [
            {"case_id": "c1", "query_id": "q1", "relevant": {"d1": 3, "d2": 1}},
            {"case_id": "c2", "query_id": "q2", "relevant": {"d3": 2}},
        ],
    }
    p = tmp_path / "gold.json"
    p.write_text(json.dumps(gold), encoding="utf-8")
    cases = load_gold_set(p)
    rankings = {"c1": ["d1", "x", "d2"], "c2": ["x", "d3"]}
    summary = evaluate_rankings("baseline", cases, rankings)
    assert summary.cases == 2
    assert 0 <= summary.recall_at_5 <= 1
    assert 0 <= summary.ndcg_at_10 <= 1
    assert 0 <= summary.mrr <= 1


def test_gold_set_has_minimum_60_cases() -> None:
    cases = load_gold_set(GOLD_SET)
    assert len(cases) >= 60


def test_compare_rules_vs_rules_semantic_reproducible() -> None:
    cases = load_gold_set(GOLD_SET)
    r1 = compare_rules_vs_rules_semantic(cases, dataset_version="gold-set-v0-draft", seed=42)
    r2 = compare_rules_vs_rules_semantic(cases, dataset_version="gold-set-v0-draft", seed=42)
    assert report_to_dict(r1) == report_to_dict(r2)
    assert r1.cases >= 60
    assert len(r1.systems) == 2
    assert {s.system for s in r1.systems} == {"rules", "rules+semantic"}
    for s in r1.systems:
        assert 0 <= s.recall_at_5 <= 1
        assert 0 <= s.ndcg_at_10 <= 1
        assert 0 <= s.mrr <= 1
