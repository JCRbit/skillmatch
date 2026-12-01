from skillmatch.modules.embeddings.benchmark import run_benchmark


def test_benchmark_reports_embedding_and_retrieval_separately() -> None:
    result = run_benchmark(corpus_size=200, queries=50, top_k=5)
    assert result.corpus_size == 200
    assert result.queries == 50
    assert result.top_k == 5
    assert result.embedding_p50_ms >= 0
    assert result.embedding_p95_ms >= 0
    assert result.retrieval_p50_ms >= 0
    assert result.retrieval_p95_ms >= 0
    # E-01 acceptance: p95 < 300ms on documented corpus/hardware.
    assert result.embedding_p95_ms < 300
    assert result.retrieval_p95_ms < 300
    assert result.model_name
    assert result.dimensions > 0
    assert "platform" in result.hardware
