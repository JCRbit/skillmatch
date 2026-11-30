"""Reproducible local benchmark for E-01 embedding adapter + embedded index."""

from __future__ import annotations

import argparse
import json
import platform
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from skillmatch.modules.embeddings.adapter import HashingEmbedder
from skillmatch.modules.embeddings.index import EmbeddedVectorIndex


@dataclass(frozen=True)
class BenchmarkResult:
    """Measured p50/p95 timings for embedding and retrieval."""

    model_name: str
    dimensions: int
    corpus_size: int
    queries: int
    top_k: int
    embedding_p50_ms: float
    embedding_p95_ms: float
    retrieval_p50_ms: float
    retrieval_p95_ms: float
    hardware: dict[str, str]
    python_version: str


def _percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * p
    f = int(k)
    c = min(f + 1, len(ordered) - 1)
    if f == c:
        return ordered[f]
    return ordered[f] + (ordered[c] - ordered[f]) * (k - f)


def _synthetic_corpus(size: int) -> list[str]:
    skills = [
        "python fastapi sql postgresql docker git",
        "react typescript css html accessibility testing",
        "java spring boot sql kubernetes ci cd",
        "data analysis pandas sql dashboards communication",
        "nodejs express mongodb rest api docker",
        "qa automation playwright pytest selenium api testing",
    ]
    return [
        f"Junior candidate profile {i}: {skills[i % len(skills)]}. Project {i % 20}."
        for i in range(size)
    ]


def run_benchmark(corpus_size: int = 1000, queries: int = 100, top_k: int = 10) -> BenchmarkResult:
    """Run embedding and retrieval benchmarks separately on a synthetic corpus."""
    embedder = HashingEmbedder()
    index = EmbeddedVectorIndex()
    corpus = _synthetic_corpus(corpus_size)
    query_texts = _synthetic_corpus(queries)

    embed_times_ms: list[float] = []
    vectors = []
    for text in corpus:
        t0 = time.perf_counter()
        vec = embedder.embed_text(text)
        embed_times_ms.append((time.perf_counter() - t0) * 1000)
        vectors.append(vec)
    for i, vec in enumerate(vectors):
        index.upsert(f"doc-{i}", vec, {"id": f"doc-{i}"})

    retrieval_times_ms: list[float] = []
    for text in query_texts:
        qvec = embedder.embed_text(text)
        t0 = time.perf_counter()
        index.search(qvec, k=top_k)
        retrieval_times_ms.append((time.perf_counter() - t0) * 1000)

    hardware = {
        "platform": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "machine": platform.machine(),
    }
    return BenchmarkResult(
        model_name=embedder.model_name,
        dimensions=embedder.dimensions,
        corpus_size=corpus_size,
        queries=queries,
        top_k=top_k,
        embedding_p50_ms=round(_percentile(embed_times_ms, 0.50), 4),
        embedding_p95_ms=round(_percentile(embed_times_ms, 0.95), 4),
        retrieval_p50_ms=round(_percentile(retrieval_times_ms, 0.50), 4),
        retrieval_p95_ms=round(_percentile(retrieval_times_ms, 0.95), 4),
        hardware=hardware,
        python_version=platform.python_version(),
    )


def main() -> None:
    """CLI entry point for running the E-01 benchmark."""
    parser = argparse.ArgumentParser(description="Run E-01 embedding benchmark")
    parser.add_argument("--corpus-size", type=int, default=1000)
    parser.add_argument("--queries", type=int, default=100)
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    result = run_benchmark(corpus_size=args.corpus_size, queries=args.queries, top_k=args.top_k)
    payload = asdict(result)
    print(json.dumps(payload, indent=2, ensure_ascii=False))  # noqa: T201
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()
