"""Google auth (GIS ID token) tests with mocked token verification."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient
from httpx import Response

from skillmatch.modules.identity.google import GoogleAuthError, GoogleIdentity

PASSWORD = "correct horse battery staple"  # noqa: S105
ORIGIN = {"Origin": "http://localhost:5173"}
BAD_ORIGIN = {"Origin": "https://evil.example"}


def _google_identity(
    *,
    sub: str = "google-sub-1",
    email: str = "guser@example.test",
    email_verified: bool = True,
) -> GoogleIdentity:
    return GoogleIdentity(subject=sub, email=email, email_verified=email_verified, name="G User")


def _challenge(client: TestClient) -> str:
    r = client.post("/api/v1/auth/google/challenge", headers=ORIGIN)
    assert r.status_code == 200
    return r.json()["nonce"]


def _post_google(
    client: TestClient,
    *,
    credential: str = "fake-token-0123456789",
    role: str | None = None,
    nonce: str | None = None,
    headers: dict[str, str] | None = None,
) -> Response:
    body = {"credential": credential}
    if role is not None:
        body["role"] = role
    if nonce is not None:
        body["nonce"] = nonce
    return client.post("/api/v1/auth/google", json=body, headers=headers or ORIGIN)


def test_google_new_user_registers_as_talento(account_client: TestClient) -> None:
    nonce = _challenge(account_client)
    with patch(
        "skillmatch.api.auth.verify_google_id_token", return_value=_google_identity()
    ) as verify:
        r = _post_google(account_client, role="talento", nonce=nonce)
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["email"] == "guser@example.test"
    assert body["user"]["role"] == "talento"
    assert body["access_token"]
    assert verify.call_args.kwargs["nonce"] == nonce


def test_google_existing_linked_user_logs_in(account_client: TestClient) -> None:
    ident = _google_identity(sub="google-sub-2", email="linked@example.test")
    nonce = _challenge(account_client)
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        r1 = _post_google(account_client, role="empresa", nonce=nonce)
    assert r1.status_code == 200
    nonce2 = _challenge(account_client)
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        r2 = _post_google(account_client, nonce=nonce2)
    assert r2.status_code == 200
    assert r2.json()["user"]["email"] == "linked@example.test"
    assert r2.json()["user"]["role"] == "empresa"


def test_google_email_conflict_does_not_auto_link(account_client: TestClient) -> None:
    reg = account_client.post(
        "/api/v1/auth/register",
        json={"email": "local@example.test", "password": PASSWORD, "role": "talento"},
    )
    assert reg.status_code == 201
    nonce = _challenge(account_client)
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        return_value=_google_identity(sub="google-sub-3", email="local@example.test"),
    ):
        r = _post_google(account_client, role="talento", nonce=nonce)
    assert r.status_code == 409


def test_google_invalid_token_rejected(account_client: TestClient) -> None:
    nonce = _challenge(account_client)
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        side_effect=GoogleAuthError("Invalid Google credential."),
    ):
        r = _post_google(
            account_client, role="talento", nonce=nonce, credential="bad-token-0123456789"
        )
    assert r.status_code == 401


def test_google_unverified_email_rejected(account_client: TestClient) -> None:
    nonce = _challenge(account_client)
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        return_value=_google_identity(email_verified=False),
    ):
        r = _post_google(account_client, role="talento", nonce=nonce)
    assert r.status_code == 400


def test_google_admin_role_rejected(account_client: TestClient) -> None:
    nonce = _challenge(account_client)
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        return_value=_google_identity(sub="google-sub-admin", email="admin@example.test"),
    ):
        r = _post_google(account_client, role="admin", nonce=nonce)
    assert r.status_code == 422


def test_google_nonce_replay_rejected(account_client: TestClient) -> None:
    nonce = _challenge(account_client)
    ident = _google_identity(sub="google-sub-nonce", email="nonce@example.test")
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        ok = _post_google(account_client, role="talento", nonce=nonce)
        assert ok.status_code == 200
        replay = _post_google(account_client, role="talento", nonce=nonce)
    assert replay.status_code == 401


def test_google_invalid_nonce_rejected(account_client: TestClient) -> None:
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        return_value=_google_identity(sub="google-sub-badnonce", email="badnonce@example.test"),
    ):
        r = _post_google(account_client, role="talento", nonce="not-a-real-nonce-123456")
    assert r.status_code == 401


def test_google_missing_nonce_rejected(account_client: TestClient) -> None:
    # nonce required by schema
    r = account_client.post(
        "/api/v1/auth/google",
        json={"credential": "fake-token-0123456789", "role": "talento"},
        headers=ORIGIN,
    )
    assert r.status_code == 422


def test_google_expired_nonce_rejected(account_client: TestClient) -> None:
    from skillmatch.modules.identity.google import google_nonce_store

    nonce = google_nonce_store.issue()
    # force expiry
    with google_nonce_store._lock:
        google_nonce_store._items[nonce].expires_at = 0
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        return_value=_google_identity(sub="google-sub-exp", email="exp@example.test"),
    ):
        r = _post_google(account_client, role="talento", nonce=nonce)
    assert r.status_code == 401


def test_verify_google_id_token_rejects_bad_issuer_and_nonce_and_unverified() -> None:
    import pytest

    from skillmatch.modules.identity.google import verify_google_id_token

    base_payload = {
        "iss": "https://accounts.google.com",
        "sub": "s1",
        "email": "a@b.test",
        "email_verified": True,
        "nonce": "n1",
    }
    with (
        patch(
            "skillmatch.modules.identity.google.id_token.verify_oauth2_token",
            return_value={**base_payload, "iss": "https://evil.example"},
        ),
        pytest.raises(GoogleAuthError),
    ):
        verify_google_id_token(credential="tok", client_id="cid", nonce="n1")
    with (
        patch(
            "skillmatch.modules.identity.google.id_token.verify_oauth2_token",
            return_value={**base_payload, "nonce": "other"},
        ),
        pytest.raises(GoogleAuthError),
    ):
        verify_google_id_token(credential="tok", client_id="cid", nonce="n1")
    # email_verified false is accepted by verifier but flagged by caller; verifier returns identity
    with patch(
        "skillmatch.modules.identity.google.id_token.verify_oauth2_token",
        return_value={**base_payload, "email_verified": False},
    ):
        ident = verify_google_id_token(credential="tok", client_id="cid", nonce="n1")
        assert ident.email_verified is False


def test_google_origin_rejected(account_client: TestClient) -> None:
    # challenge with bad origin
    bad = account_client.post("/api/v1/auth/google/challenge", headers=BAD_ORIGIN)
    assert bad.status_code == 403
    # auth with bad origin
    nonce = _challenge(account_client)
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        return_value=_google_identity(sub="google-sub-origin", email="origin@example.test"),
    ):
        r = _post_google(account_client, role="talento", nonce=nonce, headers=BAD_ORIGIN)
    assert r.status_code == 403


def test_google_link_requires_auth_and_prevents_takeover(account_client: TestClient) -> None:
    reg = account_client.post(
        "/api/v1/auth/register",
        json={"email": "a@example.test", "password": PASSWORD, "role": "talento"},
    )
    assert reg.status_code == 201
    token_a = account_client.post(
        "/api/v1/auth/login", json={"email": "a@example.test", "password": PASSWORD}
    ).json()["access_token"]

    ident = _google_identity(sub="google-sub-link", email="a@example.test")
    nonce = _challenge(account_client)
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        ok = account_client.post(
            "/api/v1/auth/google/link",
            json={"credential": "fake-token-0123456789", "nonce": nonce},
            headers={**ORIGIN, "Authorization": f"Bearer {token_a}"},
        )
    assert ok.status_code == 200

    reg2 = account_client.post(
        "/api/v1/auth/register",
        json={"email": "b@example.test", "password": PASSWORD, "role": "talento"},
    )
    assert reg2.status_code == 201
    token_b = account_client.post(
        "/api/v1/auth/login", json={"email": "b@example.test", "password": PASSWORD}
    ).json()["access_token"]
    nonce2 = _challenge(account_client)
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        conflict = account_client.post(
            "/api/v1/auth/google/link",
            json={"credential": "fake-token-0123456789", "nonce": nonce2},
            headers={**ORIGIN, "Authorization": f"Bearer {token_b}"},
        )
    assert conflict.status_code == 409


def test_linked_providers_reflects_google_link_state(account_client: TestClient) -> None:
    reg = account_client.post(
        "/api/v1/auth/register",
        json={"email": "prov@example.test", "password": PASSWORD, "role": "talento"},
    )
    assert reg.status_code == 201
    token = account_client.post(
        "/api/v1/auth/login", json={"email": "prov@example.test", "password": PASSWORD}
    ).json()["access_token"]
    headers = {**ORIGIN, "Authorization": f"Bearer {token}"}

    before = account_client.get(
        "/api/v1/auth/me/linked-providers", headers={"Authorization": f"Bearer {token}"}
    )
    assert before.status_code == 200
    assert before.json()["google_linked"] is False

    nonce = _challenge(account_client)
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        return_value=_google_identity(sub="google-sub-prov", email="prov@example.test"),
    ):
        link = account_client.post(
            "/api/v1/auth/google/link",
            json={"credential": "fake-token-0123456789", "nonce": nonce},
            headers=headers,
        )
    assert link.status_code == 200

    after = account_client.get(
        "/api/v1/auth/me/linked-providers", headers={"Authorization": f"Bearer {token}"}
    )
    assert after.status_code == 200
    assert after.json()["google_linked"] is True


def test_google_link_missing_nonce_rejected(account_client: TestClient) -> None:
    reg = account_client.post(
        "/api/v1/auth/register",
        json={"email": "lnonce@example.test", "password": PASSWORD, "role": "talento"},
    )
    assert reg.status_code == 201
    token = account_client.post(
        "/api/v1/auth/login", json={"email": "lnonce@example.test", "password": PASSWORD}
    ).json()["access_token"]
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        return_value=_google_identity(sub="google-sub-lnonce", email="lnonce@example.test"),
    ):
        r = account_client.post(
            "/api/v1/auth/google/link",
            json={"credential": "fake-token-0123456789"},
            headers={**ORIGIN, "Authorization": f"Bearer {token}"},
        )
    assert r.status_code == 422


def test_google_link_bad_origin_rejected(account_client: TestClient) -> None:
    reg = account_client.post(
        "/api/v1/auth/register",
        json={"email": "lorigin@example.test", "password": PASSWORD, "role": "talento"},
    )
    assert reg.status_code == 201
    token = account_client.post(
        "/api/v1/auth/login", json={"email": "lorigin@example.test", "password": PASSWORD}
    ).json()["access_token"]
    nonce = _challenge(account_client)
    with patch(
        "skillmatch.api.auth.verify_google_id_token",
        return_value=_google_identity(sub="google-sub-lorigin", email="lorigin@example.test"),
    ):
        r = account_client.post(
            "/api/v1/auth/google/link",
            json={"credential": "fake-token-0123456789", "nonce": nonce},
            headers={**BAD_ORIGIN, "Authorization": f"Bearer {token}"},
        )
    assert r.status_code == 403


def test_google_linked_user_can_login_with_google(account_client: TestClient) -> None:
    # B + C + D: existing password user links google, then logs in with google
    reg = account_client.post(
        "/api/v1/auth/register",
        json={"email": "flow@example.test", "password": PASSWORD, "role": "empresa"},
    )
    assert reg.status_code == 201
    token = account_client.post(
        "/api/v1/auth/login", json={"email": "flow@example.test", "password": PASSWORD}
    ).json()["access_token"]
    ident = _google_identity(sub="google-sub-flow", email="flow@example.test")
    nonce = _challenge(account_client)
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        link = account_client.post(
            "/api/v1/auth/google/link",
            json={"credential": "fake-token-0123456789", "nonce": nonce},
            headers={**ORIGIN, "Authorization": f"Bearer {token}"},
        )
    assert link.status_code == 200
    # D: login with google
    nonce2 = _challenge(account_client)
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        login = _post_google(account_client, nonce=nonce2)
    assert login.status_code == 200
    assert login.json()["user"]["email"] == "flow@example.test"
    assert login.json()["user"]["role"] == "empresa"


def test_google_deactivated_user_rejected(account_client: TestClient) -> None:
    ident = _google_identity(sub="google-sub-deact", email="deact@example.test")
    nonce = _challenge(account_client)
    with patch("skillmatch.api.auth.verify_google_id_token", return_value=ident):
        r = _post_google(account_client, role="talento", nonce=nonce)
    assert r.status_code == 200

    # simulate deactivated linked user via patched get_linked_user
    class Inactive:
        id = "x"
        email = "deact@example.test"
        role = "talento"
        status = "inactive"

    nonce2 = _challenge(account_client)
    with (
        patch("skillmatch.api.auth.verify_google_id_token", return_value=ident),
        patch("skillmatch.api.auth.get_linked_user", return_value=Inactive()),
    ):
        r2 = _post_google(account_client, nonce=nonce2)
    assert r2.status_code == 401
