"""Bounded, read-only access to public GitHub repository metadata."""

from __future__ import annotations

import asyncio
import http.client
import json
import re
from dataclasses import dataclass
from datetime import datetime
from email.message import Message
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

_GITHUB_HOST = "github.com"
_API_HOST = "api.github.com"
_REQUEST_TIMEOUT_SECONDS = 3.0
_MAX_RESPONSE_BYTES = 256_000
_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_MANUAL_MESSAGE = (
    "GitHub could not provide this repository preview. You can enter the project manually."
)


@dataclass(frozen=True)
class GitHubRepositoryPreview:
    """Safe metadata preview or a signal to continue with manual entry."""

    repository_url: str
    available: bool
    name: str | None = None
    description: str | None = None
    primary_language: str | None = None
    topics: tuple[str, ...] = ()
    updated_at: datetime | None = None
    manual_entry_message: str | None = None


class _NoRedirect(HTTPRedirectHandler):
    """Reject redirects so the connector never follows a response to another host."""

    def redirect_request(
        self,
        _req: Request,
        _fp: object,
        _code: int,
        _msg: str,
        _headers: Message,
        _newurl: str,
    ) -> Request | None:
        return None


def canonicalize_repository_url(value: str) -> tuple[str, str]:
    """Validate a user-selected GitHub repository URL and return canonical URL/API path."""
    if not value or value != value.strip() or any(ord(char) < 32 for char in value):
        raise ValueError("Enter an HTTPS GitHub repository URL.")

    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme.lower() != "https"
            or parsed.hostname is None
            or parsed.hostname.lower() != _GITHUB_HOST
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port is not None
            or parsed.query
            or parsed.fragment
            or "%" in parsed.path
            or "\\" in parsed.path
        ):
            raise ValueError("Enter an HTTPS GitHub repository URL.")
    except ValueError as exc:
        raise ValueError("Enter an HTTPS GitHub repository URL.") from exc

    path = parsed.path.strip("/")
    segments = path.split("/")
    if len(segments) != 2:
        raise ValueError("Enter a URL for one GitHub repository.")

    owner, repository = segments
    if repository.endswith(".git"):
        repository = repository[:-4]
    if (
        not owner
        or not repository
        or owner in {".", ".."}
        or repository in {".", ".."}
        or len(owner) > 39
        or len(repository) > 100
        or not _SEGMENT_RE.fullmatch(owner)
        or not _SEGMENT_RE.fullmatch(repository)
    ):
        raise ValueError("Enter a valid GitHub owner and repository name.")

    return f"https://github.com/{owner}/{repository}", f"{owner}/{repository}"


def _read_repository(api_path: str) -> dict[str, Any]:
    """Fetch one small public repository response, without redirects or credentials."""
    request = Request(
        f"https://{_API_HOST}/repos/{api_path}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "SkillMatch-read-only-connector",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        method="GET",
    )
    opener = build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=_REQUEST_TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise OSError("GitHub returned an unexpected status.")
            payload = response.read(_MAX_RESPONSE_BYTES + 1)
        if len(payload) > _MAX_RESPONSE_BYTES:
            raise OSError("GitHub response exceeded the size limit.")
        data = json.loads(payload)
    except (
        HTTPError,
        URLError,
        TimeoutError,
        OSError,
        http.client.HTTPException,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as exc:
        raise OSError("GitHub repository metadata is unavailable.") from exc

    if not isinstance(data, dict):
        raise OSError("GitHub returned an invalid response.")
    return data


def _optional_text(value: object, *, limit: int) -> str | None:
    """Return bounded text metadata, rejecting unexpected provider response types."""
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError("Invalid repository metadata.")
    return value


class GitHubRepositoryConnector:
    """Fetch read-only metadata for a single public repository selected by the candidate."""

    def __init__(self) -> None:
        """Create a connector without opening a network connection."""

    async def preview(self, repository_url: str) -> GitHubRepositoryPreview:
        """Return metadata when available, otherwise a manual-entry fallback response."""
        canonical_url, api_path = canonicalize_repository_url(repository_url)
        try:
            data = await asyncio.to_thread(_read_repository, api_path)
            name = _optional_text(data.get("name"), limit=100)
            description = _optional_text(data.get("description"), limit=1_000)
            language = _optional_text(data.get("language"), limit=100)
            topics_data = data.get("topics", [])
            if (
                not name
                or not isinstance(topics_data, list)
                or len(topics_data) > 30
                or any(not isinstance(topic, str) or len(topic) > 100 for topic in topics_data)
            ):
                raise ValueError("Invalid repository metadata.")
            updated_value = data.get("updated_at")
            updated_at = (
                datetime.fromisoformat(updated_value.replace("Z", "+00:00"))
                if isinstance(updated_value, str) and len(updated_value) <= 40
                else None
            )
            return GitHubRepositoryPreview(
                repository_url=canonical_url,
                available=True,
                name=name,
                description=description,
                primary_language=language,
                topics=tuple(topics_data),
                updated_at=updated_at,
            )
        except (OSError, ValueError, TypeError):
            return GitHubRepositoryPreview(
                repository_url=canonical_url,
                available=False,
                manual_entry_message=_MANUAL_MESSAGE,
            )
