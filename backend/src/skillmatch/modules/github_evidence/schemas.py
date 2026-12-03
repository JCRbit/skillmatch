"""Validated HTTP request and response schemas for GitHub repository previews."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from skillmatch.modules.github_evidence.client import canonicalize_repository_url


class GitHubRepositoryPreviewRequest(BaseModel):
    """A candidate-selected public GitHub repository URL."""

    model_config = ConfigDict(extra="forbid")

    repository_url: Annotated[str, StringConstraints(min_length=1, max_length=500)]

    @field_validator("repository_url")
    @classmethod
    def _validate_repository_url(cls, value: str) -> str:
        """Accept only HTTPS URLs naming one repository on github.com."""
        canonical_url, _ = canonicalize_repository_url(value)
        return canonical_url


class GitHubRepositoryPreviewRead(BaseModel):
    """Preview data plus an explicit signal that manual entry remains available."""

    model_config = ConfigDict(from_attributes=True)

    repository_url: str
    available: bool
    name: str | None = None
    description: str | None = None
    primary_language: str | None = None
    languages: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    pushed_at: datetime | None = None
    updated_at: datetime | None = None
    readme: str | None = None
    error_kind: str | None = None
    suggested: bool = False
    manual_entry_message: str | None = None
    manual_entry_available: bool = True
