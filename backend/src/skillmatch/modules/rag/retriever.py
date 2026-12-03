"""Tenant-scoped retrieval backed by the local embedded vector index."""

from __future__ import annotations

from skillmatch.modules.embeddings import EmbeddedVectorIndex, EmbeddingAdapter
from skillmatch.modules.rag.types import (
    MAX_QUERY_LENGTH,
    MAX_RETRIEVAL_LIMIT,
    MIN_RETRIEVAL_SIMILARITY,
    RetrievedChunk,
)


class EmbeddedTenantChunkRetriever:
    """Apply tenant ACL filtering in the index before scoring or returning chunk content."""

    def __init__(self, *, index: EmbeddedVectorIndex, embedder: EmbeddingAdapter) -> None:
        self._index = index
        self._embedder = embedder

    def retrieve_authorized(
        self, *, tenant_id: str, query: str, limit: int
    ) -> list[RetrievedChunk]:
        """Retrieve bounded chunks after filtering index records to the requested tenant."""
        if (
            not tenant_id.strip()
            or tenant_id != tenant_id.strip()
            or not query.strip()
            or len(query) > MAX_QUERY_LENGTH
            or limit <= 0
        ):
            return []

        results = self._index.search(
            self._embedder.embed_text(query),
            k=min(limit, MAX_RETRIEVAL_LIMIT),
            metadata_filter={"tenant_id": tenant_id},
        )
        chunks: list[RetrievedChunk] = []
        for result in results:
            if (
                not -1.0 <= result.score <= 1.0
                or result.score < MIN_RETRIEVAL_SIMILARITY
            ):
                continue
            metadata = result.metadata
            source_id = metadata.get("source_id")
            source_title = metadata.get("source_title")
            text = metadata.get("text")
            if (
                not isinstance(source_id, str)
                or not source_id.strip()
                or not isinstance(source_title, str)
                or not source_title.strip()
                or not isinstance(text, str)
                or not text.strip()
            ):
                continue
            chunks.append(
                RetrievedChunk(
                    chunk_id=result.record_id,
                    tenant_id=tenant_id,
                    source_id=source_id,
                    source_title=source_title,
                    text=text,
                    similarity=result.score,
                )
            )
        return chunks
