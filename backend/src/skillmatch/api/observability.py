"""Request correlation and operational endpoints (task P-05).

The middleware gives every request an id, echoes it back in the ``X-Request-ID`` header and
publishes it to the logging context, so every log line of that request carries it. ``/ready``
reports whether the process can serve traffic (it checks the database); ``/version`` reports the
code that is running.
"""

import uuid
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

from skillmatch import __version__
from skillmatch.api.deps import SessionDep, SettingsDep
from skillmatch.core.config import Settings
from skillmatch.core.errors import RateLimitedError, rate_limited_response
from skillmatch.core.logging import REQUEST_ID_HEADER, get_logger, request_id_var
from skillmatch.core.rate_limit import RateLimiter, rules_for_path

logger = get_logger(__name__)

router = APIRouter(tags=["operations"])


def _incoming_request_id(request: Request) -> str | None:
    """Return the id supplied by the caller, if it looks usable.

    A caller-supplied id is only a correlation hint, so it is length-limited and stripped of
    control characters before being echoed; it is never used for authorization.
    """
    raw = request.headers.get(REQUEST_ID_HEADER, "").strip()
    if not raw or len(raw) > 128 or not raw.isprintable():
        return None
    return raw


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach a correlation id to every request and response."""

    def __init__(self, app: ASGIApp) -> None:
        """Wrap the ASGI application.

        Args:
            app: The application to wrap.
        """
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Run the request with a request id in scope.

        Args:
            request: Incoming request.
            call_next: The rest of the middleware stack and the endpoint.

        Returns:
            The response, with the request id echoed in its headers.
        """
        request_id = _incoming_request_id(request) or uuid.uuid4().hex
        token = request_id_var.set(request_id)
        request.state.request_id = request_id
        try:
            response = await call_next(request)
        finally:
            request_id_var.reset(token)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response


LOGIN_PATH = "/auth/login"
REGISTER_PATH = "/auth/register"
VERIFY_EMAIL_REQUEST_PATH = "/auth/verify-email/request"
VERIFY_EMAIL_CONFIRM_PATH = "/auth/verify-email/confirm"
PASSWORD_RESET_REQUEST_PATH = "/auth/password-reset/request"  # noqa: S105
PASSWORD_RESET_CONFIRM_PATH = "/auth/password-reset/confirm"  # noqa: S105
GOOGLE_AUTH_PATH = "/auth/google"
GOOGLE_CHALLENGE_PATH = "/auth/google/challenge"
WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def _limits(settings: Settings) -> dict[str, int]:
    """Return the per-path limit the settings configure.

    Args:
        settings: Application settings holding the configured ceilings.

    Returns:
        Mapping of path suffix to requests allowed per window. The most specific rule wins
        because :func:`rules_for_path` matches suffixes and the login and register paths are
        checked before the generic write limit.
    """
    return {
        LOGIN_PATH: settings.rate_limit_login_per_window,
        REGISTER_PATH: settings.rate_limit_register_per_window,
        VERIFY_EMAIL_REQUEST_PATH: settings.auth_action_rate_limit_per_window,
        VERIFY_EMAIL_CONFIRM_PATH: settings.auth_action_rate_limit_per_window,
        PASSWORD_RESET_REQUEST_PATH: settings.auth_action_rate_limit_per_window,
        PASSWORD_RESET_CONFIRM_PATH: settings.auth_action_rate_limit_per_window,
        GOOGLE_AUTH_PATH: settings.auth_action_rate_limit_per_window,
        GOOGLE_CHALLENGE_PATH: settings.auth_action_rate_limit_per_window,
    }


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Refuse write requests that exceed the configured window (NFR-005).

    Reads are not limited: they are cheap, cacheable and already scoped to the caller. Writes are,
    because each one reaches the database and the authentication routes can be guessed at.

    The client address comes from the transport, never from a header the caller controls: a
    spoofable ``X-Forwarded-For`` would make the limit trivial to bypass. Behind a proxy that
    terminates TLS, the proxy must be the one that applies the limit.
    """

    def __init__(self, app: ASGIApp, *, settings: Settings, limiter: RateLimiter) -> None:
        """Wrap the ASGI application.

        Args:
            app: The application to wrap.
            settings: Application settings holding the configured ceilings.
            limiter: Counter shared by every request of this process.
        """
        super().__init__(app)
        self._settings = settings
        self._limiter = limiter

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Count the request and refuse it when the window is exhausted.

        Args:
            request: Incoming request.
            call_next: The rest of the middleware stack and the endpoint.

        Returns:
            The endpoint response, or a problem-details ``429`` carrying ``Retry-After``.

        Raises:
            RateLimitedError: The caller exceeded the limit of this window.
        """
        if request.method not in WRITE_METHODS:
            return await call_next(request)

        limit = rules_for_path(_limits(self._settings), request.url.path)
        if limit is None:
            limit = self._settings.rate_limit_write_per_window
        if limit <= 0:
            return await call_next(request)

        client = request.client.host if request.client else "unknown"
        retry_after = self._limiter.check(
            f"{request.method}:{request.url.path}:{client}",
            limit=limit,
            window_seconds=self._settings.rate_limit_window_seconds,
        )
        if retry_after is not None:
            logger.warning("Rate limit exceeded")
            # Answered here and not raised: this middleware runs outside the exception handlers,
            # so an exception would reach the client as a generic 500.
            return rate_limited_response(RateLimitedError(retry_after), request.url.path)

        return await call_next(request)


class ReadinessCheck(BaseModel):
    """Result of a single readiness check."""

    status: Literal["ok", "unavailable"] = "ok"


class ReadinessResponse(BaseModel):
    """Result of the readiness probe."""

    status: Literal["ok", "unavailable"]
    checks: dict[str, ReadinessCheck]


class VersionResponse(BaseModel):
    """Code that is running, for traceability."""

    name: str
    version: str
    environment: str
    git_sha: str


async def _database_is_ready(session: SessionDep) -> bool:
    """Return whether the database answers a trivial query."""
    try:
        await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        return False
    return True


@router.get("/ready", summary="Readiness probe")
async def ready(
    session: SessionDep,
    response: Response,
) -> ReadinessResponse:
    """Report whether this process can serve traffic.

    Unlike ``/health`` (liveness), this checks the dependencies the API cannot work without, so an
    orchestrator can take the instance out of the load balancer without restarting it. It answers
    ``503`` when a dependency is down.

    Args:
        session: Per-request database session.
        response: Response object, used to set the status code.

    Returns:
        The state of each dependency.
    """
    database_ready = await _database_is_ready(session)
    if database_ready:
        logger.info("readiness check passed", extra={"check": "database"})
    else:
        logger.warning("readiness check failed", extra={"check": "database"})
        response.status_code = 503

    return ReadinessResponse(
        status="ok" if database_ready else "unavailable",
        checks={"database": ReadinessCheck(status="ok" if database_ready else "unavailable")},
    )


@router.get("/version", summary="Running version")
async def version(settings: SettingsDep) -> VersionResponse:
    """Report the application name, version, environment and commit that is running.

    Args:
        settings: Application settings.

    Returns:
        The build identity of the process.
    """
    return VersionResponse(
        name=settings.app_name,
        version=__version__,
        environment=settings.environment.value,
        git_sha=settings.git_sha,
    )
