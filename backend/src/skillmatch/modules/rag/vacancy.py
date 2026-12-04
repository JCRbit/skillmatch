"""Build an isolated, vacancy-scoped RAG answer for the candidate chat."""

from skillmatch.modules.embeddings import EmbeddedVectorIndex, HashingEmbedder
from skillmatch.modules.jobs import VacancyMatchData
from skillmatch.modules.rag.retriever import EmbeddedTenantChunkRetriever
from skillmatch.modules.rag.service import RagService
from skillmatch.modules.rag.types import RagAnswer


def answer_vacancy_question(vacancy: VacancyMatchData, question: str) -> RagAnswer:
    """Answer from the selected vacancy's published description and requirements only."""
    tenant_id = f"company:{vacancy.company_id}"
    source_id = f"vacancy:{vacancy.id}"
    source_title = f"Vacante: {vacancy.title}"
    salary_min = str(vacancy.salary_min) if vacancy.salary_min is not None else "no especificado"
    salary_max = str(vacancy.salary_max) if vacancy.salary_max is not None else "no especificado"
    content = "\n".join(
        part
        for part in (
            vacancy.title,
            vacancy.description,
            f"Seniority: {vacancy.seniority}",
            f"Ubicación: {vacancy.location}" if vacancy.location else "",
            f"Modalidad: {vacancy.work_mode}",
            f"Tipo de contrato: {vacancy.contract_type}",
            f"Salario: {salary_min}-{salary_max} {vacancy.salary_currency}"
            if vacancy.salary_currency
            else "",
            f"Competencias esenciales: {', '.join(vacancy.essential_skills)}",
            f"Competencias deseables: {', '.join(vacancy.desirable_skills)}",
        )
        if part
    )

    embedder = HashingEmbedder()
    index = EmbeddedVectorIndex()
    index.upsert(
        source_id,
        embedder.embed_text(content),
        {
            "tenant_id": tenant_id,
            "source_id": source_id,
            "source_title": source_title,
            "text": content,
        },
    )
    retriever = EmbeddedTenantChunkRetriever(index=index, embedder=embedder)
    return RagService(retriever).answer(tenant_id=tenant_id, query=question)
