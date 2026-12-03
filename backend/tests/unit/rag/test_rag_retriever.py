from skillmatch.modules.embeddings.adapter import HashingEmbedder
from skillmatch.modules.embeddings.index import EmbeddedVectorIndex
from skillmatch.modules.rag.retriever import EmbeddedTenantChunkRetriever
from skillmatch.modules.rag.service import NO_KNOWLEDGE_ANSWER, RagService


def test_rag_uses_tenant_filter_before_retrieval_and_cites_only_authorized_source() -> None:
    embedder = HashingEmbedder()
    index = EmbeddedVectorIndex()
    index.upsert(
        "public-chunk",
        embedder.embed_text("Python FastAPI backend API"),
        {
            "tenant_id": "company-public",
            "source_id": "job-1",
            "source_title": "Backend vacancy",
            "text": "The vacancy requires Python and FastAPI.",
        },
    )
    index.upsert(
        "private-chunk",
        embedder.embed_text("Python FastAPI backend API"),
        {
            "tenant_id": "company-private",
            "source_id": "job-secret",
            "source_title": "Confidential vacancy",
            "text": "Confidential requirement: Python and FastAPI.",
        },
    )
    retriever = EmbeddedTenantChunkRetriever(index=index, embedder=embedder)

    response = RagService(retriever).answer(
        tenant_id="company-public", query="Python FastAPI", limit=10_000
    )

    assert response.grounded is True
    assert "Confidential" not in response.answer
    assert [(citation.source_id, citation.chunk_id) for citation in response.citations] == [
        ("job-1", "public-chunk")
    ]


def test_rag_retriever_fails_closed_for_missing_or_invalid_metadata() -> None:
    embedder = HashingEmbedder()
    index = EmbeddedVectorIndex()
    index.upsert(
        "missing-source",
        embedder.embed_text("Python backend"),
        {"tenant_id": "company-1", "text": "Python backend"},
    )
    retriever = EmbeddedTenantChunkRetriever(index=index, embedder=embedder)

    chunks = retriever.retrieve_authorized(tenant_id="company-1", query="Python", limit=5)
    response = RagService(retriever).answer(tenant_id="company-1", query="Python")

    assert chunks == []
    assert response.grounded is False
    assert response.answer == NO_KNOWLEDGE_ANSWER


def test_rag_retriever_discards_low_similarity_results() -> None:
    embedder = HashingEmbedder()
    index = EmbeddedVectorIndex()
    index.upsert(
        "weak-match",
        embedder.embed_text("Python FastAPI backend API"),
        {
            "tenant_id": "company-1",
            "source_id": "job-1",
            "source_title": "Backend vacancy",
            "text": "The vacancy requires Python and FastAPI.",
        },
    )
    retriever = EmbeddedTenantChunkRetriever(index=index, embedder=embedder)

    chunks = retriever.retrieve_authorized(
        tenant_id="company-1", query="¿Cuál es la oficina de Londres?", limit=5
    )

    assert chunks == []
    response = RagService(retriever).answer(
        tenant_id="company-1", query="¿Cuál es la oficina de Londres?"
    )
    assert response.grounded is False
    assert response.answer == NO_KNOWLEDGE_ANSWER
