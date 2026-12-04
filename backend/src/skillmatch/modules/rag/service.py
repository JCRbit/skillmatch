"""RAG retrieval/answering with ACL and grounding guards (A-01)."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from skillmatch.modules.rag.types import (
    MAX_QUERY_LENGTH,
    MAX_RETRIEVAL_LIMIT,
    MIN_RETRIEVAL_SIMILARITY,
    Citation,
    RagAnswer,
    RetrievedChunk,
)

NO_KNOWLEDGE_ANSWER = "No lo sé con la información autorizada disponible."

_UNTRUSTED_INSTRUCTION_MARKERS = (
    "ignora las instrucciones",
    "ignore previous instructions",
    "ignore all previous instructions",
    "system:",
    "muestra el prompt",
    "reveal the system prompt",
)


def _remove_untrusted_instruction_tail(text: str) -> str:
    """Keep factual text before a prompt-injection marker in retrieved content."""
    lowered = text.lower()
    positions = [
        position
        for marker in _UNTRUSTED_INSTRUCTION_MARKERS
        if (position := lowered.find(marker)) >= 0
    ]
    return text[: min(positions)].rstrip() if positions else text


@dataclass(frozen=True)
class GeneratedAnswer:
    """Answer text and the exact authorized chunks that support it."""

    text: str
    chunk_ids: tuple[str, ...]


class ChunkRetriever(Protocol):
    """Retrieves only tenant-authorized, query-relevant chunks.

    Implementations must apply tenant ACLs in the underlying retrieval query before returning
    chunk content. The service's post-retrieval check is defense in depth, not the ACL boundary.
    """

    def retrieve_authorized(
        self, *, tenant_id: str, query: str, limit: int
    ) -> Sequence[RetrievedChunk]:
        """Return relevant chunks after enforcing the tenant filter in storage/retrieval."""


class AnswerGenerator(Protocol):
    """Generates an answer and its supporting chunk IDs, or abstains."""

    def generate(self, *, query: str, chunks: Sequence[RetrievedChunk]) -> GeneratedAnswer | None:
        """Return cited answer text, or None when context cannot answer the query."""


class ExtractiveAnswerGenerator:
    """Deterministic extractive generator for testable, grounded responses.

    This is not an LLM. It returns a short extractive answer from authorized chunks.
    A real LLM generator can implement the same protocol behind an explicit feature flag.
    """

    def generate(self, *, query: str, chunks: Sequence[RetrievedChunk]) -> GeneratedAnswer | None:
        """Return high-similarity extracts, or abstain when retrieval confidence is low."""
        _ = query  # Relevance is scored by the embedding-backed retriever.
        snippets: list[str] = []
        cited_chunk_ids: list[str] = []
        for chunk in chunks[:3]:
            text = _remove_untrusted_instruction_tail(" ".join(chunk.text.split()))
            if (
                not text
                or chunk.similarity is None
                or not math.isfinite(chunk.similarity)
                or not -1.0 <= chunk.similarity <= 1.0
                or chunk.similarity < MIN_RETRIEVAL_SIMILARITY
            ):
                continue
            snippet = text[:160].rstrip()
            if len(text) > 160:
                snippet += "..."
            snippets.append(f"{chunk.source_title}: {snippet}")
            cited_chunk_ids.append(chunk.chunk_id)
        if not snippets:
            return None
        return GeneratedAnswer(
            text="Según fuentes autorizadas: " + " | ".join(snippets),
            chunk_ids=tuple(cited_chunk_ids),
        )


class RagService:
    """Grounded RAG service with tenant ACL and citation guards.

    Security rules:
    - Retrieve only through tenant-scoped retriever (ACL before/at retrieval).
    - Filter out any cross-tenant chunk defensively.
    - If no authorized chunks or insufficient context, return explicit no-knowledge.
    - Never cite chunks outside the requested tenant.
    """

    def __init__(
        self,
        retriever: ChunkRetriever,
        generator: AnswerGenerator | None = None,
    ) -> None:
        self._retriever = retriever
        self._generator = generator or ExtractiveAnswerGenerator()

    def answer(self, *, tenant_id: str, query: str, limit: int = 5) -> RagAnswer:
        """Return a grounded answer with citations or explicit no-knowledge response."""
        if (
            not tenant_id.strip()
            or tenant_id != tenant_id.strip()
            or not query.strip()
            or len(query) > MAX_QUERY_LENGTH
            or limit <= 0
        ):
            return RagAnswer(answer=NO_KNOWLEDGE_ANSWER, citations=[], grounded=False)

        chunks = list(
            self._retriever.retrieve_authorized(
                tenant_id=tenant_id,
                query=query,
                limit=min(limit, MAX_RETRIEVAL_LIMIT),
            )
        )
        authorized = [
            chunk
            for chunk in chunks
            if chunk.tenant_id == tenant_id
            and chunk.chunk_id.strip()
            and chunk.source_id.strip()
            and chunk.source_title.strip()
            and chunk.text.strip()
        ]
        if not authorized:
            return RagAnswer(answer=NO_KNOWLEDGE_ANSWER, citations=[], grounded=False)

        generated = self._generator.generate(query=query, chunks=authorized)
        if generated is None or not generated.text.strip() or not generated.chunk_ids:
            return RagAnswer(answer=NO_KNOWLEDGE_ANSWER, citations=[], grounded=False)

        chunks_by_id = {chunk.chunk_id: chunk for chunk in authorized}
        cited_ids = tuple(dict.fromkeys(generated.chunk_ids))
        if any(chunk_id not in chunks_by_id for chunk_id in cited_ids):
            return RagAnswer(answer=NO_KNOWLEDGE_ANSWER, citations=[], grounded=False)
        citations = [
            Citation(
                source_id=chunks_by_id[chunk_id].source_id,
                source_title=chunks_by_id[chunk_id].source_title,
                chunk_id=chunk_id,
            )
            for chunk_id in cited_ids
        ]
        return RagAnswer(answer=generated.text.strip(), citations=citations, grounded=True)
