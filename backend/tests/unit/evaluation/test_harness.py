import json
from pathlib import Path

from skillmatch.modules.evaluation.harness import evaluate_rankings, load_gold_set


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
