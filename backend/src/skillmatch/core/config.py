"""Application settings loaded from the environment.

Every setting uses the ``SKILLMATCH_`` prefix (for example ``SKILLMATCH_ENVIRONMENT``) and may
also be provided through a local ``.env`` file. Secrets must never be committed: use
environment variables locally and the CI secret store in pipelines.
"""

import os
from enum import StrEnum
from functools import lru_cache
from typing import Final, Self

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AUTH_SECRET_MIN_LENGTH: Final = 32
"""Minimum length of the token signing secret in staging and production (HS256 needs 256 bits)."""


class Environment(StrEnum):
    """Deployment environments the application can run in."""

    LOCAL = "local"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Typed and immutable application configuration.

    Attributes:
        app_name: Human-readable service name, shown in the OpenAPI document.
        environment: Deployment environment; drives safe defaults such as API docs exposure.
        debug: Enables verbose diagnostics. Forbidden in production.
        cors_allowed_origins: Browser origins allowed to call the API cross-origin.
        database_url: Database connection string.
        auth_service_secret: Secret used to sign and verify access tokens.
        auth_token_ttl_seconds: Lifetime of an issued access token, in seconds.
        audit_pseudonym_key: Secret key that pseudonymises identifiers in audit events.
        rate_limit_login_per_window: Login attempts allowed per client address and window.
        rate_limit_register_per_window: Registrations allowed per client address and window.
        rate_limit_write_per_window: Other write requests allowed per client address and window.
        rate_limit_window_seconds: Length of the rate-limiting window, in seconds.
        log_level: Minimum level for the JSON application logs.
        git_sha: Commit the running image was built from.
    """

    model_config = SettingsConfigDict(
        env_prefix="SKILLMATCH_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    app_name: str = "SkillMatch API"
    environment: Environment = Environment.LOCAL
    debug: bool = False
    cors_allowed_origins: list[str] = Field(default_factory=list)
    github_connector_enabled: bool = Field(
        default=True,
        description="Enable the optional read-only GitHub repository preview connector.",
    )

    # Añadido: Lee SKILLMATCH_DATABASE_URL o DATABASE_URL (del .env)
    database_url: str = Field(  # type: ignore[pydantic-alias]
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/skillmatch",
        validation_alias=AliasChoices(
            "SKILLMATCH_DATABASE_URL",
            "DATABASE_URL",
        ),
    )

    @field_validator("database_url")
    @classmethod
    def _normalize_postgres_url(cls, value: str) -> str:
        """Use asyncpg when a platform supplies a driver-neutral PostgreSQL URL."""
        if value.startswith("postgres://"):
            return f"postgresql+asyncpg://{value.removeprefix('postgres://')}"
        if value.startswith("postgresql://"):
            return f"postgresql+asyncpg://{value.removeprefix('postgresql://')}"
        return value

    # --- Authentication boundary -------------------------------------------------------
    # The API never trusts a client-supplied identifier: callers present a bearer token that
    # this service verifies. See ``skillmatch.core.security``. The secret is not required at
    # start-up (a missing secret makes every protected request fail with 401), so importing the
    # settings never breaks; production deployments must set it.
    auth_service_secret: SecretStr = Field(
        default=SecretStr(""),
        description="Secret that signs and verifies access tokens.",
    )
    auth_token_ttl_seconds: int = Field(default=900, ge=1)

    # --- Audit trail (task B-08) --------------------------------------------------------
    # Key of the HMAC that turns user and resource identifiers into the opaque references stored
    # in audit events. Staging and production refuse to audit without a key of at least 32
    # characters (checked when the first event is recorded); local runs and tests fall back to a
    # public development key. Rotating the key breaks the link between old and new references.
    audit_pseudonym_key: SecretStr = Field(
        default=SecretStr(""),
        description="Secret key of the audit pseudonymisation HMAC.",
    )

    # --- Rate limiting (task B-09, NFR-005) ----------------------------------------------
    # Requests allowed per window and per client address. The counters live in each worker's
    # memory, so with N workers the effective ceiling is the configured one times N; that is
    # stated in docs/RATE_LIMITING.md instead of being hidden. A limit of 0 disables the limiter
    # for that route group, which is what the test environment uses so the suite can hammer the
    # API without hitting its own ceilings.
    rate_limit_login_per_window: int = Field(default=10, ge=0)
    rate_limit_register_per_window: int = Field(default=5, ge=0)
    rate_limit_write_per_window: int = Field(default=120, ge=0)
    rate_limit_window_seconds: int = Field(default=60, ge=1)

    # --- Frontend / email / auth recovery (B-11, local test-safe defaults) -------------
    frontend_base_url: str = Field(
        default="http://localhost:5173",
        description="Base URL used to build verification/reset links in emails.",
    )
    email_delivery_mode: str = Field(
        default="console",
        description="Email delivery mode: console (dev/test) or smtp.",
    )
    email_from: str = Field(
        default="no-reply@skillmatch.local", description="Sender email address."
    )
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: SecretStr = Field(default=SecretStr(""))
    smtp_use_tls: bool = True
    email_verification_ttl_seconds: int = Field(default=3600, ge=60)
    password_reset_ttl_seconds: int = Field(default=1800, ge=60)
    auth_action_rate_limit_per_window: int = Field(default=5, ge=0)

    # --- Google OAuth (optional; real flow requires configured provider credentials) ------
    google_oauth_client_id: str = ""
    google_oauth_client_secret: SecretStr = Field(default=SecretStr(""))
    google_oauth_redirect_uri: str = ""

    # --- Observability (task P-05) ------------------------------------------------------
    # Logs are emitted as JSON at this level. Kept as a plain string so an invalid value never
    # stops the application from starting.
    log_level: str = "INFO"

    # Commit the image was built from. The production Dockerfile sets SKILLMATCH_GIT_SHA from the
    # build argument; "unknown" is honest about a local run, where there is no build metadata.
    # Railway's deployment SHA is the fallback when the image-specific value is unavailable.
    git_sha: str = "unknown"

    @field_validator("git_sha", mode="before")
    @classmethod
    def _fallback_to_railway_git_sha(cls, value: str | None) -> str:
        """Use Railway's commit SHA when the image-specific value is unavailable."""
        if isinstance(value, str):
            normalized = value.strip()
            if normalized and normalized.lower() != "unknown":
                return normalized

        railway_sha = os.getenv("RAILWAY_GIT_COMMIT_SHA", "").strip()
        return railway_sha or "unknown"

    @model_validator(mode="after")
    def _reject_unsafe_production_settings(self) -> Self:
        """Fail fast at start-up instead of running insecurely in production."""
        if self.environment is Environment.PRODUCTION:
            if self.debug:
                msg = "debug mode must be disabled in production"
                raise ValueError(msg)
            if "*" in self.cors_allowed_origins:
                msg = "wildcard CORS origins are not allowed in production"
                raise ValueError(msg)
        if (
            self.environment in {Environment.STAGING, Environment.PRODUCTION}
            and len(self.auth_service_secret.get_secret_value()) < AUTH_SECRET_MIN_LENGTH
        ):
            msg = (
                "SKILLMATCH_AUTH_SERVICE_SECRET must be set to at least "
                f"{AUTH_SECRET_MIN_LENGTH} characters in staging and production"
            )
            raise ValueError(msg)
        return self

    @property
    def docs_enabled(self) -> bool:
        """Whether interactive API documentation and the OpenAPI schema are exposed."""
        return self.environment is not Environment.PRODUCTION


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance.

    The result is cached; call ``get_settings.cache_clear()`` in tests that change the
    environment.
    """
    return Settings()
