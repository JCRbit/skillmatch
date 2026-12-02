"""Read-only GitHub repository preview for candidate-entered projects."""

from skillmatch.modules.github_evidence.client import (
    GitHubRepositoryConnector,
    GitHubRepositoryPreview,
    canonicalize_repository_url,
)

__all__ = ["GitHubRepositoryConnector", "GitHubRepositoryPreview", "canonicalize_repository_url"]
