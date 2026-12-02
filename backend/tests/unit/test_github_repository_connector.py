"""Validation and fallback behavior of the read-only GitHub connector."""

import asyncio

import pytest

from skillmatch.modules.github_evidence import (
    GitHubRepositoryConnector,
    canonicalize_repository_url,
)
from skillmatch.modules.github_evidence import client as github_client


@pytest.mark.parametrize(
    ("value", "expected_url", "expected_path"),
    [
        (
            "https://github.com/Example/Repository",
            "https://github.com/Example/Repository",
            "Example/Repository",
        ),
        (
            "https://github.com/Example/Repository.git/",
            "https://github.com/Example/Repository",
            "Example/Repository",
        ),
    ],
)
def test_repository_url_is_canonicalized(value: str, expected_url: str, expected_path: str) -> None:
    assert canonicalize_repository_url(value) == (expected_url, expected_path)


@pytest.mark.parametrize(
    "value",
    [
        "http://github.com/owner/repo",
        "https://github.com.evil.example/owner/repo",
        "https://user@github.com/owner/repo",
        "https://github.com:443/owner/repo",
        "https://github.com/owner/repo/tree/main",
        "https://github.com/owner%2frepo",
        "https://github.com/../repo",
        "https://github.com/owner/repo?tab=readme",
    ],
)
def test_repository_url_rejects_non_repository_and_untrusted_urls(value: str) -> None:
    with pytest.raises(ValueError, match=r"Enter|valid"):
        canonicalize_repository_url(value)


def test_preview_returns_bounded_repository_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        github_client,
        "_read_repository",
        lambda _path: {
            "name": "sample",
            "description": "A synthetic project",
            "language": "Python",
            "topics": ["api", "demo"],
            "updated_at": "2026-12-01T10:00:00Z",
        },
    )

    preview = asyncio.run(GitHubRepositoryConnector().preview("https://github.com/example/sample"))

    assert preview.available is True
    assert preview.repository_url == "https://github.com/example/sample"
    assert preview.name == "sample"
    assert preview.primary_language == "Python"
    assert preview.topics == ("api", "demo")
    assert preview.manual_entry_message is None


@pytest.mark.parametrize("failure", [OSError("offline"), ValueError("invalid response")])
def test_preview_falls_back_to_manual_entry(
    monkeypatch: pytest.MonkeyPatch, failure: Exception
) -> None:
    def unavailable(_path: str) -> dict[str, object]:
        raise failure

    monkeypatch.setattr(github_client, "_read_repository", unavailable)

    preview = asyncio.run(GitHubRepositoryConnector().preview("https://github.com/example/sample"))

    assert preview.available is False
    assert preview.repository_url == "https://github.com/example/sample"
    assert preview.manual_entry_message is not None


def test_preview_request_canonicalizes_repository_url() -> None:
    from skillmatch.modules.github_evidence import GitHubRepositoryPreviewRequest

    request = GitHubRepositoryPreviewRequest(
        repository_url="https://github.com/Example/Repository.git/"
    )

    assert request.repository_url == "https://github.com/Example/Repository"
