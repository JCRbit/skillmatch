from dataclasses import dataclass

from skillmatch.modules.rag.service import NO_KNOWLEDGE_ANSWER, RagService
from skillmatch.modules.rag.types import RetrievedChunk


@dataclass
class FakeRetriever:
    chunks: list[RetrievedChunk]

    def retrieve(self, *, tenant_id: str, query: str, limit: int = 5) -> list[RetrievedChunk]:
        _ = (tenant_id, query, limit)
        return list(self.chunks)


def test_rag_returns_no_knowledge_when_no_authorized_chunks() -> None:
    svc = RagService(FakeRetriever([]))
    res = svc.answer(tenant_id="t1", query="¿Qué stack usan?")
    assert res.grounded is False
    assert res.answer == NO_KNOWLEDGE_ANSWER
    assert res.citations == []


def test_rag_rejects_cross_tenant_chunks() -> None:
    svc = RagService(
        FakeRetriever([RetrievedChunk("c1", "t2", "s1", "Doc otro tenant", "secreto")])
    )
    res = svc.answer(tenant_id="t1", query="dame info")
    assert res.grounded is False
    assert res.answer == NO_KNOWLEDGE_ANSWER
    assert res.citations == []


def test_rag_returns_grounded_answer_with_citations() -> None:
    svc = RagService(
        FakeRetriever(
            [
                RetrievedChunk("c1", "t1", "s1", "Vacante Backend", "Python y FastAPI"),
                RetrievedChunk("c2", "t1", "s2", "Empresa", "Trabajo remoto"),
            ]
        )
    )
    res = svc.answer(tenant_id="t1", query="stack")
    assert res.grounded is True
    assert res.answer != NO_KNOWLEDGE_ANSWER
    assert [c.source_id for c in res.citations] == ["s1", "s2"]
