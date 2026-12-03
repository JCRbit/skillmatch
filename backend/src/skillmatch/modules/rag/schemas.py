"""HTTP schemas for the vacancy RAG chat."""

from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from skillmatch.modules.rag.types import MAX_QUERY_LENGTH, RagAnswer


class RagQuestion(BaseModel):
    """A bounded candidate question about one vacancy."""

    model_config = ConfigDict(extra="forbid")

    question: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUERY_LENGTH),
    ]


class CitationRead(BaseModel):
    """A source shown alongside a grounded answer."""

    source_id: str
    source_title: str
    chunk_id: str


class RagAnswerRead(BaseModel):
    """A grounded answer or explicit no-knowledge response."""

    answer: str
    citations: list[CitationRead] = Field(default_factory=list)
    grounded: bool

    @classmethod
    def from_answer(cls, answer: RagAnswer) -> Self:
        """Convert the application result to the public API shape."""
        return cls(
            answer=answer.answer,
            citations=[
                CitationRead(
                    source_id=citation.source_id,
                    source_title=citation.source_title,
                    chunk_id=citation.chunk_id,
                )
                for citation in answer.citations
            ],
            grounded=answer.grounded,
        )
