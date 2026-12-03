"""RAG preparation types (A-01)."""

from __future__ import annotations

from dataclasses import dataclass

MAX_RETRIEVAL_LIMIT = 20
MAX_QUERY_LENGTH = 2_000
MIN_RETRIEVAL_SIMILARITY = 0.25


@dataclass(frozen=True)
class RetrievedChunk:
    """A chunk retrieved from an authorized corpus."""

    chunk_id: str
    tenant_id: str
    source_id: str
    source_title: str
    text: str
    similarity: float | None = None


@dataclass(frozen=True)
class Citation:
    """Source citation returned to the user."""

    source_id: str
    source_title: str
    chunk_id: str


@dataclass(frozen=True)
class RagAnswer:
    """Grounded answer with citations or explicit refusal."""

    answer: str
    citations: list[Citation]
    grounded: bool
