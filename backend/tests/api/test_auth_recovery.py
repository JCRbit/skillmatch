"""Email verification and password reset flows (B-11)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from skillmatch.modules.identity.models import (
    AuthEmailVerificationToken,
    AuthPasswordResetToken,
    User,
)
from skillmatch.modules.identity.recovery import _hash_token

PASSWORD = "correct horse battery staple"  # noqa: S105
EMAIL = "recover@skillmatch.test"


def _register(client: TestClient, email: str = EMAIL) -> None:
    r = client.post(
        "/api/v1/auth/register", json={"email": email, "password": PASSWORD, "role": "talento"}
    )
    assert r.status_code == 201, r.text


def _login(client: TestClient, email: str = EMAIL, password: str = PASSWORD):  # noqa: ANN202
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def _token_for(user_email: str, session_factory: object, model: object):  # noqa: ANN202
    async def _get() -> object:
        async with session_factory() as session:  # type: ignore[attr-defined]
            user = (
                await session.execute(select(User).where(User.email == user_email))
            ).scalar_one()
            return (
                (
                    await session.execute(
                        select(model).where(model.user_id == user.id).order_by(model.id.desc())  # type: ignore[arg-type]
                    )
                )
                .scalars()
                .first()
            )

    return asyncio.run(_get())


def test_password_reset_request_is_generic_for_unknown_user(account_client: TestClient) -> None:
    r = account_client.post(
        "/api/v1/auth/password-reset/request", json={"email": "missing@example.test"}
    )
    assert r.status_code == 200
    assert "If the account exists" in r.json()["message"]


def test_password_reset_flow_invalidates_old_jwt(
    account_client: TestClient, account_db: object
) -> None:
    _register(account_client)
    login = _login(account_client)
    assert login.status_code == 200
    old_token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {old_token}"}
    me = account_client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200

    # get reset token from DB and use it
    row = _token_for(EMAIL, account_db, AuthPasswordResetToken)
    # request one
    r = account_client.post("/api/v1/auth/password-reset/request", json={"email": EMAIL})
    assert r.status_code == 200
    row = _token_for(EMAIL, account_db, AuthPasswordResetToken)
    assert row is not None
    # create a known raw token by inserting our own? easier: call confirm with invalid first
    bad = account_client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": "x" * 32, "new_password": "new-password-12345"},
    )
    assert bad.status_code == 400

    # manually set a known token hash for determinism
    raw = "test-reset-token-0123456789abcdef"

    async def _set() -> None:
        async with account_db() as session:  # type: ignore[attr-defined]
            row2 = (
                (
                    await session.execute(
                        select(AuthPasswordResetToken).order_by(AuthPasswordResetToken.id.desc())
                    )
                )
                .scalars()
                .first()
            )
            row2.token_hash = _hash_token(raw)
            row2.expires_at = datetime.now(UTC) + timedelta(minutes=10)
            row2.used_at = None
            await session.commit()

    asyncio.run(_set())

    ok = account_client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw, "new_password": "new-password-12345"},
    )
    assert ok.status_code == 200

    # old JWT should now be rejected (token_version bumped)
    me2 = account_client.get("/api/v1/auth/me", headers=headers)
    assert me2.status_code == 401

    # new login works
    login2 = _login(account_client, password="new-password-12345")  # noqa: S106
    assert login2.status_code == 200

    # reused token rejected
    reused = account_client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw, "new_password": "another-password-123"},
    )
    assert reused.status_code == 400


def test_verify_email_confirm_rejects_invalid_and_accepts_valid(
    account_client: TestClient, account_db: object
) -> None:
    _register(account_client, "verify@skillmatch.test")
    raw = "verify-token-0123456789abcdef"

    async def _set() -> None:
        async with account_db() as session:  # type: ignore[attr-defined]
            row = (
                (
                    await session.execute(
                        select(AuthEmailVerificationToken).order_by(
                            AuthEmailVerificationToken.id.desc()
                        )
                    )
                )
                .scalars()
                .first()
            )
            assert row is not None
            row.token_hash = _hash_token(raw)
            row.expires_at = datetime.now(UTC) + timedelta(minutes=10)
            row.used_at = None
            await session.commit()

    asyncio.run(_set())

    bad = account_client.post(
        "/api/v1/auth/verify-email/confirm", json={"token": "wrong-token-0123456789"}
    )
    assert bad.status_code == 400

    ok = account_client.post("/api/v1/auth/verify-email/confirm", json={"token": raw})
    assert ok.status_code == 200

    # reused
    reused = account_client.post("/api/v1/auth/verify-email/confirm", json={"token": raw})
    assert reused.status_code == 400


def test_expired_reset_token_rejected(account_client: TestClient, account_db: object) -> None:
    _register(account_client, "expired@skillmatch.test")
    account_client.post(
        "/api/v1/auth/password-reset/request", json={"email": "expired@skillmatch.test"}
    )
    raw = "expired-token-0123456789abcdef"

    async def _set() -> None:
        async with account_db() as session:  # type: ignore[attr-defined]
            row = (
                (
                    await session.execute(
                        select(AuthPasswordResetToken).order_by(AuthPasswordResetToken.id.desc())
                    )
                )
                .scalars()
                .first()
            )
            row.token_hash = _hash_token(raw)
            row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
            row.used_at = None
            await session.commit()

    asyncio.run(_set())
    r = account_client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw, "new_password": "new-password-12345"},
    )
    assert r.status_code == 400
