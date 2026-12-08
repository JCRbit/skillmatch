"""Google auth (GIS ID token) tests with mocked token verification."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from skillmatch.modules.identity.google import GoogleIdentity, GoogleAuthError

PASSWORD = "correct horse battery staple"  # noqa: S105


def _google_identity(*, sub="google-sub-1", email="guser@example.test", email_verified=True):
    return GoogleIdentity(subject=sub, email=email, email_verified=email_verified, name="G User")


def test_google_new_user_registers_as_talento(account_client: TestClient) -> None:
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=_google_identity()):
        r = account_client.post("/api/v1/auth/google", json={"credential": "fake-token-0123456789", "role": "talento"})
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["email"] == "guser@example.test"
    assert body["user"]["role"] == "talento"
    assert body["access_token"]


def test_google_existing_linked_user_logs_in(account_client: TestClient) -> None:
    ident = _google_identity(sub="google-sub-2", email="linked@example.test")
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        r1 = account_client.post("/api/v1/auth/google", json={"credential": "fake-token-0123456789", "role": "empresa"})
        assert r1.status_code == 200
        r2 = account_client.post("/api/v1/auth/google", json={"credential": "fake-token-0123456789"})
    assert r2.status_code == 200
    assert r2.json()["user"]["email"] == "linked@example.test"
    assert r2.json()["user"]["role"] == "empresa"


def test_google_email_conflict_does_not_auto_link(account_client: TestClient) -> None:
    # existing local account
    reg = account_client.post("/api/v1/auth/register", json={"email": "local@example.test", "password": PASSWORD, "role": "talento"})
    assert reg.status_code == 201
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=_google_identity(sub="google-sub-3", email="local@example.test")):
        r = account_client.post("/api/v1/auth/google", json={"credential": "fake-token-0123456789", "role": "talento"})
    assert r.status_code == 409


def test_google_invalid_token_rejected(account_client: TestClient) -> None:
    with patch("skillmatch.api.auth.verify_google_id_token", side_effect=GoogleAuthError("Invalid Google credential.")):
        r = account_client.post("/api/v1/auth/google", json={"credential": "bad-token-0123456789", "role": "talento"})
    assert r.status_code == 401


def test_google_unverified_email_rejected(account_client: TestClient) -> None:
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=_google_identity(email_verified=False)):
        r = account_client.post("/api/v1/auth/google", json={"credential": "fake-token-0123456789", "role": "talento"})
    assert r.status_code == 400


def test_google_admin_role_rejected(account_client: TestClient) -> None:
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=_google_identity(sub="google-sub-admin", email="admin@example.test")):
        r = account_client.post("/api/v1/auth/google", json={"credential": "fake-token-0123456789", "role": "admin"})
    assert r.status_code == 422


def test_google_link_requires_auth_and_prevents_takeover(account_client: TestClient) -> None:
    # user A links google
    reg = account_client.post("/api/v1/auth/register", json={"email": "a@example.test", "password": PASSWORD, "role": "talento"})
    assert reg.status_code == 201
    login = account_client.post("/api/v1/auth/login", json={"email": "a@example.test", "password": PASSWORD})
    token_a = login.json()["access_token"]

    ident = _google_identity(sub="google-sub-link", email="a@example.test")
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        ok = account_client.post("/api/v1/auth/google/link", json={"credential": "fake-token-0123456789"}, headers={"Authorization": f"Bearer {token_a}"})
    assert ok.status_code == 200

    # user B tries to link same google identity
    reg2 = account_client.post("/api/v1/auth/register", json={"email": "b@example.test", "password": PASSWORD, "role": "talento"})
    assert reg2.status_code == 201
    login2 = account_client.post("/api/v1/auth/login", json={"email": "b@example.test", "password": PASSWORD})
    token_b = login2.json()["access_token"]
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        conflict = account_client.post("/api/v1/auth/google/link", json={"credential": "fake-token-0123456789"}, headers={"Authorization": f"Bearer {token_b}"})
    assert conflict.status_code == 409
