"""Validation and fallback behavior of the read-only GitHub connector."""

import asyncio
import base64
import json
from email.message import Message
from urllib.error import HTTPError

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
        (
            "https://www.github.com/Example/Repository/",
            "https://github.com/Example/Repository",
            "Example/Repository",
        ),
        (
            "https://GITHUB.COM/Example/Repository",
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
        "https://localhost/owner/repo",
        "https://127.0.0.1/owner/repo",
        "https://github.com/owner/repo%3f@evil.test",
    ],
)
def test_repository_url_rejects_non_repository_and_untrusted_urls(value: str) -> None:
    with pytest.raises(ValueError, match=r"URL|repositorio"):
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
            "created_at": "2026-01-01T10:00:00Z",
            "pushed_at": "2026-12-01T09:00:00Z",
        },
    )
    monkeypatch.setattr(
        github_client,
        "_read_optional_endpoint",
        lambda _path, endpoint: (
            {"Python": 120, "TypeScript": 40}
            if endpoint == "languages"
            else {"content": base64.b64encode(b"# Synthetic README").decode()}
        ),
    )

    preview = asyncio.run(GitHubRepositoryConnector().preview("https://github.com/example/sample"))

    assert preview.available is True
    assert preview.repository_url == "https://github.com/example/sample"
    assert preview.name == "sample"
    assert preview.primary_language == "Python"
    assert preview.topics == ("api", "demo")
    assert preview.languages == ("Python", "TypeScript")
    assert preview.created_at is not None
    assert preview.pushed_at is not None
    assert preview.readme == "# Synthetic README"
    assert preview.manual_entry_message is None
    assert preview.suggested is True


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
    assert preview.suggested is False


@pytest.mark.parametrize(
    ("status", "error_kind"),
    [(404, "not_found"), (403, "rate_limit"), (429, "rate_limit")],
)
def test_preview_classifies_github_http_errors(
    monkeypatch: pytest.MonkeyPatch, status: int, error_kind: str
) -> None:
    def unavailable(_path: str) -> dict[str, object]:
        raise HTTPError(
            "https://api.github.com/repos/example/sample", status, "failed", Message(), None
        )

    monkeypatch.setattr(github_client, "_read_repository", unavailable)
    preview = asyncio.run(GitHubRepositoryConnector().preview("https://github.com/example/sample"))
    assert preview.available is False
    assert preview.error_kind == error_kind
    assert preview.manual_entry_message is not None


def test_preview_classifies_timeout_and_malformed_json(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def timeout(_path: str) -> dict[str, object]:
        raise TimeoutError()

    monkeypatch.setattr(github_client, "_read_repository", timeout)
    timeout_preview = asyncio.run(
        GitHubRepositoryConnector().preview("https://github.com/example/sample")
    )
    assert timeout_preview.error_kind == "timeout"

    monkeypatch.setattr(
        github_client,
        "_read_repository",
        lambda _path: (_ for _ in ()).throw(json.JSONDecodeError("bad", "{", 0)),
    )
    malformed = asyncio.run(
        GitHubRepositoryConnector().preview("https://github.com/example/sample")
    )
    assert malformed.error_kind == "invalid_response"


def test_preview_falls_back_when_optional_metadata_times_out(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        github_client,
        "_read_repository",
        lambda _path: {"name": "sample", "topics": []},
    )
    monkeypatch.setattr(
        github_client,
        "_read_optional_endpoint",
        lambda _path, _suffix: (_ for _ in ()).throw(TimeoutError()),
    )

    preview = asyncio.run(GitHubRepositoryConnector().preview("https://github.com/example/sample"))

    assert preview.available is False
    assert preview.error_kind == "timeout"
    assert preview.manual_entry_message is not None


def test_preview_request_canonicalizes_repository_url() -> None:
    from skillmatch.modules.github_evidence import GitHubRepositoryPreviewRequest

    request = GitHubRepositoryPreviewRequest(
        repository_url="https://github.com/Example/Repository.git/"
    )

    assert request.repository_url == "https://github.com/Example/Repository"
