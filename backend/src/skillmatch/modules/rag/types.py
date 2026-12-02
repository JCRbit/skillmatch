"""RAG preparation types (A-01)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievedChunk:
    """A chunk retrieved from an authorized corpus."""

    chunk_id: str
    tenant_id: str
    source_id: str
    source_title: str
    text: str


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
