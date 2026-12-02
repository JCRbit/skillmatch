from skillmatch.modules.embeddings.adapter import HashingEmbedder


def test_hashing_embedder_returns_fixed_dimension_vector() -> None:
    embedder = HashingEmbedder(dimensions=128)
    vec = embedder.embed_text("Python FastAPI PostgreSQL")
    assert len(vec) == 128
    assert any(v != 0.0 for v in vec)


def test_hashing_embedder_is_deterministic() -> None:
    embedder = HashingEmbedder()
    a = embedder.embed_text("React TypeScript Docker")
    b = embedder.embed_text("React TypeScript Docker")
    assert a == b


def test_hashing_embedder_empty_text_returns_zero_vector() -> None:
    embedder = HashingEmbedder(dimensions=64)
    assert embedder.embed_text("   ") == [0.0] * 64


def test_hashing_embedder_batch_matches_single() -> None:
    embedder = HashingEmbedder()
    texts = ["python sql", "react css"]
    batch = embedder.embed_texts(texts)
    assert batch == [embedder.embed_text(t) for t in texts]
