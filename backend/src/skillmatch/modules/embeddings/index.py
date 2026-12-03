"""Embedded in-memory vector index for semantic retrieval experiments."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class VectorRecord:
    """A vectorized record with minimal metadata."""

    record_id: str
    vector: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SearchResult:
    """A retrieval hit."""

    record_id: str
    score: float
    metadata: dict[str, Any]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity for already-normalized or raw vectors."""
    if len(a) != len(b):
        raise ValueError("Vector dimensions must match")
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for x, y in zip(a, b, strict=True):
        dot += x * y
        norm_a += x * x
        norm_b += y * y
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (math.sqrt(norm_a) * math.sqrt(norm_b))


class EmbeddedVectorIndex:
    """Simple embedded vector index.

    Keeps vectors in memory; intended for MVP/local benchmarks. No PII should be
    stored in metadata.
    """

    def __init__(self) -> None:
        self._records: dict[str, VectorRecord] = {}

    def upsert(
        self, record_id: str, vector: list[float], metadata: dict[str, Any] | None = None
    ) -> None:
        """Insert or replace a vector record."""
        self._records[record_id] = VectorRecord(
            record_id=record_id,
            vector=vector,
            metadata=dict(metadata or {}),
        )

    def remove(self, record_id: str) -> None:
        """Remove a record by id if present."""
        self._records.pop(record_id, None)

    def clear(self) -> None:
        """Remove all records."""
        self._records.clear()

    def __len__(self) -> int:
        """Return the number of indexed records."""
        return len(self._records)

    def search(
        self,
        query_vector: list[float],
        k: int = 10,
        *,
        metadata_filter: Mapping[str, object] | None = None,
    ) -> list[SearchResult]:
        """Return top-k records, applying metadata ACL filters before vector scoring."""
        if k <= 0:
            return []
        eligible_records = (
            record
            for record in self._records.values()
            if metadata_filter is None
            or all(record.metadata.get(key) == value for key, value in metadata_filter.items())
        )
        scored = [
            SearchResult(
                record_id=record.record_id,
                score=cosine_similarity(query_vector, record.vector),
                metadata=dict(record.metadata),
            )
            for record in eligible_records
        ]
        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:k]
