"""Bounded, read-only access to public GitHub repository metadata."""

from __future__ import annotations

import asyncio
import base64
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
_WWW_GITHUB_HOST = "www.github.com"
_API_HOST = "api.github.com"
_REQUEST_TIMEOUT_SECONDS = 3.0
_MAX_RESPONSE_BYTES = 256_000
_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_MANUAL_MESSAGE = (
    "GitHub no pudo proporcionar la vista previa. Puedes completar el proyecto manualmente."
)


@dataclass(frozen=True)
class GitHubRepositoryPreview:
    """Safe metadata preview or a signal to continue with manual entry."""

    repository_url: str
    available: bool
    name: str | None = None
    description: str | None = None
    primary_language: str | None = None
    languages: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    created_at: datetime | None = None
    pushed_at: datetime | None = None
    updated_at: datetime | None = None
    readme: str | None = None
    error_kind: str | None = None
    suggested: bool = False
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
        raise ValueError("La URL no parece un repositorio de GitHub. Usa una URL HTTPS válida.")

    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme.lower() != "https"
            or parsed.hostname is None
            or parsed.hostname.lower() not in {_GITHUB_HOST, _WWW_GITHUB_HOST}
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port is not None
            or parsed.query
            or parsed.fragment
            or "%" in parsed.path
            or "\\" in parsed.path
        ):
            raise ValueError("La URL no parece un repositorio de GitHub. Usa una URL HTTPS válida.")
    except ValueError as exc:
        raise ValueError(
            "La URL no parece un repositorio de GitHub. Usa una URL HTTPS válida."
        ) from exc

    path = parsed.path.strip("/")
    segments = path.split("/")
    if len(segments) != 2:
        raise ValueError("Indica la URL de un único repositorio de GitHub.")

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
        raise ValueError("La URL no parece un repositorio de GitHub válido.")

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
    except HTTPError:
        raise
    except TimeoutError:
        raise
    except URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise TimeoutError("GitHub request timed out.") from exc
        raise OSError("GitHub repository metadata is unavailable.") from exc
    except (
        OSError,
        http.client.HTTPException,
        UnicodeDecodeError,
    ) as exc:
        raise OSError("GitHub repository metadata is unavailable.") from exc

    if not isinstance(data, dict):
        raise OSError("GitHub returned an invalid response.")
    return data


def _read_optional_endpoint(api_path: str, suffix: str) -> object:
    """Fetch one allowlisted metadata endpoint using the same response bounds."""
    request = Request(
        f"https://{_API_HOST}/repos/{api_path}/{suffix}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "SkillMatch-read-only-connector",
        },
        method="GET",
    )
    with build_opener(_NoRedirect()).open(request, timeout=_REQUEST_TIMEOUT_SECONDS) as response:
        payload = response.read(_MAX_RESPONSE_BYTES + 1)
    if len(payload) > _MAX_RESPONSE_BYTES:
        raise OSError("GitHub response exceeded the size limit.")
    return json.loads(payload)


async def _read_optional_metadata(api_path: str, suffix: str) -> object:
    """Treat a missing README as empty, but preserve rate, network and timeout failures."""
    try:
        return await asyncio.to_thread(_read_optional_endpoint, api_path, suffix)
    except HTTPError as exc:
        if suffix == "readme" and exc.code == 404:
            return {}
        raise
    except URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise TimeoutError("GitHub request timed out.") from exc
        raise OSError("GitHub repository metadata is unavailable.") from exc


def _parse_datetime(data: dict[str, Any], key: str) -> datetime | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > 40:
        raise ValueError("Invalid repository date.")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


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
            created_at = _parse_datetime(data, "created_at")
            pushed_at = _parse_datetime(data, "pushed_at")
            updated_at = _parse_datetime(data, "updated_at")
            language_data = await _read_optional_metadata(api_path, "languages")
            readme_data = await _read_optional_metadata(api_path, "readme")
            readme_encoded = readme_data.get("content") if isinstance(readme_data, dict) else None
            readme = None
            if isinstance(readme_encoded, str):
                readme_bytes = base64.b64decode(readme_encoded, validate=False)
                readme = readme_bytes[:20_000].decode("utf-8", errors="replace")
            languages = (
                tuple(
                    language
                    for language, size in language_data.items()
                    if isinstance(language, str) and isinstance(size, int) and size >= 0
                )
                if isinstance(language_data, dict)
                else ()
            )
            return GitHubRepositoryPreview(
                repository_url=canonical_url,
                available=True,
                name=name,
                description=description,
                primary_language=language,
                languages=languages,
                topics=tuple(topics_data),
                created_at=created_at,
                pushed_at=pushed_at,
                updated_at=updated_at,
                readme=readme,
                suggested=True,
            )
        except HTTPError as exc:
            if exc.code == 404:
                kind = "not_found"
            elif exc.code in {403, 429}:
                kind = "rate_limit"
            else:
                kind = "http_error"
            return GitHubRepositoryPreview(
                repository_url=canonical_url,
                available=False,
                error_kind=kind,
                manual_entry_message=_MANUAL_MESSAGE,
            )
        except TimeoutError:
            return GitHubRepositoryPreview(
                repository_url=canonical_url,
                available=False,
                error_kind="timeout",
                manual_entry_message=_MANUAL_MESSAGE,
            )
        except OSError:
            return GitHubRepositoryPreview(
                repository_url=canonical_url,
                available=False,
                error_kind="network",
                manual_entry_message=_MANUAL_MESSAGE,
            )
        except (ValueError, TypeError):
            return GitHubRepositoryPreview(
                repository_url=canonical_url,
                available=False,
                error_kind="invalid_response",
                manual_entry_message=_MANUAL_MESSAGE,
            )
