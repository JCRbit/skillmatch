"""RAG retrieval/answering with ACL and grounding guards (A-01)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from skillmatch.modules.rag.types import Citation, RagAnswer, RetrievedChunk

NO_KNOWLEDGE_ANSWER = "No lo sé con la información autorizada disponible."


class ChunkRetriever(Protocol):
    """Retrieves chunks for a tenant-scoped query (ACL at/before retrieval)."""

    def retrieve(self, *, tenant_id: str, query: str, limit: int = 5) -> Sequence[RetrievedChunk]:
        """Return chunks for the tenant and query."""


class AnswerGenerator(Protocol):
    """Generates a grounded answer from authorized chunks."""

    def generate(self, *, query: str, chunks: Sequence[RetrievedChunk]) -> str | None:
        """Return answer text, or None when context is insufficient."""


class ExtractiveAnswerGenerator:
    """Deterministic extractive generator for testable, grounded responses.

    This is not an LLM. It returns a short extractive answer from authorized chunks.
    A real LLM generator can implement the same protocol behind an explicit feature flag.
    """

    def generate(self, *, query: str, chunks: Sequence[RetrievedChunk]) -> str | None:
        """Return a deterministic extractive answer from authorized chunks."""
        if not chunks:
            return None
        _ = query
        snippets: list[str] = []
        for chunk in chunks[:3]:
            text = " ".join(chunk.text.split())
            if not text:
                continue
            snippet = text[:160].rstrip()
            if len(text) > 160:
                snippet += "..."
            snippets.append(f"{chunk.source_title}: {snippet}")
        if not snippets:
            return None
        return "Según fuentes autorizadas: " + " | ".join(snippets)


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
        if not tenant_id.strip() or not query.strip() or limit <= 0:
            return RagAnswer(answer=NO_KNOWLEDGE_ANSWER, citations=[], grounded=False)

        chunks = list(self._retriever.retrieve(tenant_id=tenant_id, query=query, limit=limit))
        authorized = [c for c in chunks if c.tenant_id == tenant_id and c.chunk_id and c.source_id]
        if not authorized:
            return RagAnswer(answer=NO_KNOWLEDGE_ANSWER, citations=[], grounded=False)

        generated = self._generator.generate(query=query, chunks=authorized)
        if not generated:
            return RagAnswer(answer=NO_KNOWLEDGE_ANSWER, citations=[], grounded=False)

        citations = [
            Citation(source_id=c.source_id, source_title=c.source_title, chunk_id=c.chunk_id)
            for c in authorized
        ]
        return RagAnswer(answer=generated, citations=citations, grounded=True)
