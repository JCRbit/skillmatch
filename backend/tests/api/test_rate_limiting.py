"""Rate limiting on the write endpoints (NFR-005, task B-09).

The limiter is tested where it can fail:

- the window itself, with an injected clock, so no test sleeps;
- the middleware, through a real application and a real request, including the ``Retry-After``
  header and the fact that reads are not limited;
- the boundaries: a limit of ``0`` disables the rule, and an exhausted window does not leak
  whether the request would have succeeded.
"""

from collections.abc import AsyncGenerator, Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.app import create_app
from skillmatch.core.config import Environment, Settings
from skillmatch.core.errors import RateLimitedError
from skillmatch.core.rate_limit import SWEEP_THRESHOLD, FixedWindowRateLimiter, rules_for_path


class _Clock:
    """A monotonic clock the test moves by hand."""

    def __init__(self) -> None:
        """Start at a fixed instant."""
        self.now = 1_000.0

    def __call__(self) -> float:
        """Return the current instant."""
        return self.now

    def advance(self, seconds: float) -> None:
        """Move time forward."""
        self.now += seconds


@pytest.fixture
def clock() -> _Clock:
    """A clock under the test's control."""
    return _Clock()


@pytest.fixture
def limiter(clock: _Clock) -> FixedWindowRateLimiter:
    """A limiter driven by the test's clock."""
    return FixedWindowRateLimiter(_clock=clock)


@pytest.fixture
def limited_settings() -> Settings:
    """Settings with small, explicit ceilings.

    The signing secret is set so the login route answers ``401`` instead of refusing early for
    lack of configuration: this file is about the ceiling, not about the secret.
    """
    return Settings(
        environment=Environment.TEST,
        auth_service_secret=SecretStr("rate-limit-test-secret-0123456789ab"),
        rate_limit_login_per_window=2,
        rate_limit_register_per_window=1,
        rate_limit_write_per_window=3,
        rate_limit_window_seconds=60,
    )


@pytest.fixture
def limited_client(
    limited_settings: Settings,
    limiter: FixedWindowRateLimiter,
) -> Iterator[TestClient]:
    """Client of an application whose limiter is driven by the test's clock."""
    app = create_app(limited_settings, rate_limiter=limiter)
    with TestClient(app) as client:
        yield client


# --------------------------------------------------------------------------- the window
def test_hits_up_to_the_limit_are_allowed_and_the_next_one_is_not(
    limiter: FixedWindowRateLimiter,
) -> None:
    for _ in range(3):
        assert limiter.check("login:1.2.3.4", limit=3, window_seconds=60) is None

    retry_after = limiter.check("login:1.2.3.4", limit=3, window_seconds=60)

    assert retry_after == 60


def test_the_window_resets_after_its_length(limiter: FixedWindowRateLimiter, clock: _Clock) -> None:
    for _ in range(3):
        limiter.check("login:1.2.3.4", limit=3, window_seconds=60)
    assert limiter.check("login:1.2.3.4", limit=3, window_seconds=60) is not None

    clock.advance(60)

    assert limiter.check("login:1.2.3.4", limit=3, window_seconds=60) is None


def test_keys_are_counted_separately(limiter: FixedWindowRateLimiter) -> None:
    limiter.check("login:1.1.1.1", limit=1, window_seconds=60)

    assert limiter.check("login:1.1.1.1", limit=1, window_seconds=60) is not None
    assert limiter.check("login:2.2.2.2", limit=1, window_seconds=60) is None


def test_a_zero_limit_disables_the_rule(limiter: FixedWindowRateLimiter) -> None:
    for _ in range(100):
        assert limiter.check("login:1.2.3.4", limit=0, window_seconds=60) is None


def test_the_limiter_drops_expired_windows_instead_of_growing_forever(
    limiter: FixedWindowRateLimiter, clock: _Clock
) -> None:
    for index in range(SWEEP_THRESHOLD):
        limiter.check(f"login:{index}", limit=1, window_seconds=1)

    clock.advance(2)
    limiter.check("login:new", limit=1, window_seconds=1)

    # The sweep runs when the dict reaches the threshold, so the expired windows are gone and
    # only the new one is left.
    assert len(limiter._windows) == 1


def test_reset_forgets_every_counted_window(limiter: FixedWindowRateLimiter) -> None:
    limiter.check("login:1.2.3.4", limit=1, window_seconds=60)
    limiter.reset()

    assert limiter.check("login:1.2.3.4", limit=1, window_seconds=60) is None


# --------------------------------------------------------------------------- the rules
def test_the_most_specific_rule_matches_by_suffix() -> None:
    rules = {"/auth/login": 2, "/auth/register": 1}

    assert rules_for_path(rules, "/api/v1/auth/login") == 2
    assert rules_for_path(rules, "/api/v1/auth/register") == 1
    assert rules_for_path(rules, "/api/v1/jobs") is None


# --------------------------------------------------------------------------- the middleware
def test_the_login_route_answers_429_with_retry_after(
    limited_client: TestClient,
) -> None:
    # An invalid body answers 422 without touching the database, so this file needs no schema.
    body = {"email": "not-an-email", "password": "whatever"}

    first = limited_client.post("/api/v1/auth/login", json=body)
    second = limited_client.post("/api/v1/auth/login", json=body)
    third = limited_client.post("/api/v1/auth/login", json=body)

    assert first.status_code == 422  # the ceiling is not reached yet
    assert second.status_code == 422
    assert third.status_code == 429
    assert third.headers["Retry-After"].isdigit()
    assert third.json()["code"] == "rate_limited"
    assert third.json()["status"] == 429


def test_a_refused_request_is_indistinguishable_from_one_that_would_have_failed(
    limited_client: TestClient,
) -> None:
    body = {"email": "not-an-email", "password": "whatever"}
    for _ in range(2):
        limited_client.post("/api/v1/auth/login", json=body)

    refused = limited_client.post("/api/v1/auth/login", json=body)

    assert refused.status_code == 429
    # The body of a 429 never says whether the request itself was valid.
    assert "not-an-email" not in refused.text


def test_reads_are_not_limited(limited_client: TestClient) -> None:
    for _ in range(10):
        response = limited_client.get("/api/v1/auth/me")

    assert response.status_code == 401  # not 429: reads do not spend the budget


def test_a_disabled_limiter_lets_everything_through() -> None:
    """A limit of 0 is not an error: the route answers its own result every time."""
    settings = Settings(
        environment=Environment.TEST,
        auth_service_secret=SecretStr("rate-limit-test-secret-0123456789ab"),
        rate_limit_login_per_window=0,
        rate_limit_register_per_window=0,
        rate_limit_write_per_window=0,
    )
    client = TestClient(create_app(settings))
    body = {"email": "not-an-email", "password": "whatever"}

    # An invalid body answers 422 before any database access, which is enough to prove that the
    # limiter let all ten requests through.
    codes = {client.post("/api/v1/auth/login", json=body).status_code for _ in range(10)}

    assert codes == {422}


def test_the_error_carries_at_least_one_second_of_wait() -> None:
    error = RateLimitedError(0)

    assert error.retry_after_seconds == 1
    assert error.status_code == 429
    assert error.code == "rate_limited"


def test_password_reset_request_is_rate_limited(limiter: FixedWindowRateLimiter) -> None:
    import asyncio

    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from sqlalchemy.pool import StaticPool

    from skillmatch.api.deps import get_db_session
    from skillmatch.core.database import Base

    engine = create_async_engine(
        "sqlite+aiosqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    async def _create() -> None:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_create())
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    settings = Settings(
        environment=Environment.TEST,
        auth_service_secret=SecretStr("rate-limit-test-secret-0123456789ab"),
        rate_limit_login_per_window=10,
        rate_limit_register_per_window=10,
        rate_limit_write_per_window=100,
        auth_action_rate_limit_per_window=2,
        rate_limit_window_seconds=60,
    )
    app = create_app(settings, rate_limiter=limiter)

    async def override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_db
    with TestClient(app) as client:
        for _ in range(2):
            ok = client.post(
                "/api/v1/auth/password-reset/request",
                json={"email": "nobody@example.test"},
            )
            assert ok.status_code == 200
        blocked = client.post(
            "/api/v1/auth/password-reset/request",
            json={"email": "nobody@example.test"},
        )
        assert blocked.status_code == 429
        assert blocked.headers.get("retry-after") is not None
    asyncio.run(engine.dispose())
