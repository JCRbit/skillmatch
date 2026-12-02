from skillmatch.modules.embeddings.adapter import HashingEmbedder
from skillmatch.modules.embeddings.index import EmbeddedVectorIndex, cosine_similarity


def test_cosine_similarity_identical_vectors() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0


def test_cosine_similarity_orthogonal_vectors() -> None:
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0


def test_embedded_index_search_returns_most_similar_first() -> None:
    embedder = HashingEmbedder()
    index = EmbeddedVectorIndex()
    index.upsert("py", embedder.embed_text("python fastapi sql backend"), {"kind": "backend"})
    index.upsert("fe", embedder.embed_text("react typescript css frontend"), {"kind": "frontend"})
    index.upsert("qa", embedder.embed_text("playwright pytest testing automation"), {"kind": "qa"})

    results = index.search(embedder.embed_text("python backend api"), k=2)
    assert len(results) == 2
    assert results[0].record_id == "py"
    assert results[0].score >= results[1].score


def test_embedded_index_upsert_and_remove() -> None:
    index = EmbeddedVectorIndex()
    index.upsert("a", [1.0, 0.0])
    assert len(index) == 1
    index.remove("a")
    assert len(index) == 0
