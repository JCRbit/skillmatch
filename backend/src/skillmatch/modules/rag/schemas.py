"""HTTP schemas for the vacancy RAG chat."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from skillmatch.modules.rag.types import MAX_QUERY_LENGTH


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


