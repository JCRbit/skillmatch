"""RAG retrieval/answering skeleton with ACL and grounding guards (A-01 prep)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from skillmatch.modules.rag.types import Citation, RagAnswer, RetrievedChunk

NO_KNOWLEDGE_ANSWER = "No lo sé con la información autorizada disponible."


class ChunkRetriever(Protocol):
    """Retrieves chunks already filtered by tenant/ACL."""

    def retrieve(self, *, tenant_id: str, query: str, limit: int = 5) -> Sequence[RetrievedChunk]:
        """Return authorized chunks for the tenant and query."""


class RagService:
    """Minimal grounded RAG service skeleton.

    Security rules:
    - Retrieve only through tenant-scoped retriever (ACL before/at retrieval).
    - If no authorized chunks, return explicit "no lo sé".
    - Never cite chunks outside the requested tenant.
    """

    def __init__(self, retriever: ChunkRetriever) -> None:
        self._retriever = retriever

    def answer(self, *, tenant_id: str, query: str, limit: int = 5) -> RagAnswer:
        """Return a grounded answer or explicit no-knowledge response."""
        chunks = list(self._retriever.retrieve(tenant_id=tenant_id, query=query, limit=limit))
        authorized = [c for c in chunks if c.tenant_id == tenant_id]
        if not authorized:
            return RagAnswer(answer=NO_KNOWLEDGE_ANSWER, citations=[], grounded=False)

        citations = [
            Citation(source_id=c.source_id, source_title=c.source_title, chunk_id=c.chunk_id)
            for c in authorized
        ]
        # Prep skeleton: deterministic grounded placeholder. Real LLM generation is follow-up.
        answer = "Respuesta basada en fuentes autorizadas: " + "; ".join(
            c.source_title for c in authorized[:2]
        )
        return RagAnswer(answer=answer, citations=citations, grounded=True)
