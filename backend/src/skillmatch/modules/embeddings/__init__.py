"""Embeddings adapter and embedded vector index (E-01)."""

from skillmatch.modules.embeddings.adapter import EmbeddingAdapter, HashingEmbedder
from skillmatch.modules.embeddings.benchmark import BenchmarkResult, run_benchmark
from skillmatch.modules.embeddings.index import EmbeddedVectorIndex, SearchResult, VectorRecord

__all__ = [
    "BenchmarkResult",
    "EmbeddedVectorIndex",
    "EmbeddingAdapter",
    "HashingEmbedder",
    "SearchResult",
    "VectorRecord",
    "run_benchmark",
]
