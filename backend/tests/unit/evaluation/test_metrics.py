from skillmatch.modules.evaluation.metrics import mrr, ndcg_at_k, recall_at_k


def test_recall_at_k() -> None:
    relevant = {"a", "b", "c"}
    ranked = ["x", "a", "y", "b", "z"]
    assert recall_at_k(relevant, ranked, 3) == 1 / 3
    assert recall_at_k(relevant, ranked, 5) == 2 / 3


def test_mrr() -> None:
    assert mrr({"b", "c"}, ["a", "b", "c"]) == 0.5
    assert mrr({"z"}, ["a", "b", "c"]) == 0.0


def test_ndcg_at_k() -> None:
    rel = {"a": 3.0, "b": 2.0, "c": 1.0}
    perfect = ["a", "b", "c"]
    assert ndcg_at_k(rel, perfect, 3) == 1.0
    bad = ["x", "y", "z"]
    assert ndcg_at_k(rel, bad, 3) == 0.0
