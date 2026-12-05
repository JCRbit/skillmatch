"""Application factory.

``create_app`` builds a fully configured FastAPI instance without import-time side effects,
which keeps tests isolated and allows several differently configured apps in one process.
Run it with ``uvicorn skillmatch.app:create_app --factory``.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from skillmatch import __version__
from skillmatch.api import health, observability
from skillmatch.api.deps import get_rate_limiter
from skillmatch.api.router import API_V1_PREFIX, api_v1_router
from skillmatch.core.config import Settings, get_settings
from skillmatch.core.errors import register_exception_handlers
from skillmatch.core.logging import configure_logging
from skillmatch.core.rate_limit import RateLimiter
from skillmatch.lifecycle_runtime import process_pending_deletions


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage resources that live as long as the application.

    Database engines, HTTP clients and similar resources are opened before ``yield`` and closed
    after it by the tasks that introduce them.
    """
    # Test apps use isolated in-memory databases; production/local apps recover committed outbox
    # jobs before accepting requests. The processor logs failures and leaves jobs retryable.
    if _app.state.run_lifecycle_on_startup:
        await process_pending_deletions()
    yield


def create_app(
    settings: Settings | None = None,
    *,
    rate_limiter: RateLimiter | None = None,
    run_lifecycle_on_startup: bool | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application.

    Args:
        settings: Configuration to use. Defaults to the settings read from the environment.
        rate_limiter: Optional limiter instance. Defaults to the process-wide limiter.
        run_lifecycle_on_startup: Run one durable outbox pass before serving requests. Defaults to
            enabled outside the test environment.

    Returns:
        A ready-to-serve application.
    """
    resolved = settings or get_settings()
    docs_enabled = resolved.docs_enabled
    process_lifecycle_at_startup = (
        resolved.environment.value != "test"
        if run_lifecycle_on_startup is None
        else run_lifecycle_on_startup
    )

    # Logs are JSON from the first line, so start-up problems are machine-readable too.
    configure_logging(resolved.log_level)

    app = FastAPI(
        title=resolved.app_name,
        version=__version__,
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
        lifespan=_lifespan,
    )
    app.state.run_lifecycle_on_startup = process_lifecycle_at_startup
    # Make every `SettingsDep` resolve to the configuration this app was built with.
    app.dependency_overrides[get_settings] = lambda: resolved

    if resolved.cors_allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=resolved.cors_allowed_origins,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
            allow_credentials=False,
        )

    # Registered last, so it wraps everything else (Starlette applies middleware in reverse):
    # every response, including CORS preflights and errors, carries a correlation id.
    app.add_middleware(observability.RequestIdMiddleware)

    # Rate limiting (NFR-005) sits inside the request id, so a refused request is logged with the
    # id the caller sees. Production uses the process-wide limiter; tests can inject an isolated
    # one.
    resolved_limiter = rate_limiter if rate_limiter is not None else get_rate_limiter()
    app.state.rate_limiter = resolved_limiter

    app.add_middleware(
        observability.RateLimitMiddleware,
        settings=resolved,
        limiter=resolved_limiter,
    )

    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(observability.router)
    app.include_router(api_v1_router, prefix=API_V1_PREFIX)
    return app
