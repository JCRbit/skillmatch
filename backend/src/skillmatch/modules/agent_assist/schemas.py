"""Pydantic schemas for candidate profile assistance (A-07)."""

from pydantic import BaseModel, ConfigDict, Field


class ProfileImprovementRead(BaseModel):
    """A profile improvement suggestion grounded in candidate-provided data."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    section: str
    suggestion: str
    reason: str


class ProfileAssistanceRead(BaseModel):
    """Editable profile suggestions and a cover letter draft."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    suggestions: tuple[ProfileImprovementRead, ...]
    cover_letter_draft: str = Field(max_length=10000)
    sources: tuple[str, ...]
    disclaimer: str = (
        "Contenido generado exclusivamente a partir de los datos declarados "
        "por el candidato. Revísalo y edítalo antes de utilizarlo."
    )
