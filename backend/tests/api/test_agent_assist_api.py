"""Candidate profile assistance API (A-07)."""

from typing import Any, Protocol

import pytest
from fastapi.testclient import TestClient

from tests.api.conftest import UserStore

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
PROFILE = "/api/v1/candidates/me"
ASSISTANCE = "/api/v1/agent-assist/profile-assistance"

PASSWORD = "correct horse battery staple"  # noqa: S105
ANA = "agent-assist-ana@skillmatch.test"
COMPANY = "agent-assist-company@skillmatch.test"

Headers = dict[str, str]


class Account(Protocol):
    def __call__(self, email: str, role: str = "talento") -> Headers: ...


@pytest.fixture
def account(account_client: TestClient, user_store: UserStore) -> Account:
    def _account(email: str, role: str = "talento") -> Headers:
        if user_store.get(email) is None:
            created = account_client.post(
                REGISTER,
                json={"email": email, "password": PASSWORD, "role": role},
            )
            assert created.status_code == 201, created.text

        login = account_client.post(
            LOGIN,
            json={"email": email, "password": PASSWORD},
        )
        assert login.status_code == 200, login.text
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return _account


@pytest.fixture
def ana(account: Account, account_client: TestClient) -> Headers:
    headers = account(ANA)
    response = account_client.post(
        PROFILE,
        json={
            "display_name": "Ana Dev",
            "summary": "Junior backend developer with Python experience.",
            "city": "Madrid",
            "languages": ["es", "en"],
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return headers


def test_profile_assistance_returns_editable_draft_from_own_profile(
    account_client: TestClient, ana: Headers
) -> None:
    response = account_client.post(ASSISTANCE, headers=ana)

    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    assert body["cover_letter_draft"]
    assert "Ana Dev" in body["cover_letter_draft"]
    assert "Junior backend developer" in body["cover_letter_draft"]
    assert body["sources"] == ["profile"]
    assert "candidato" in body["disclaimer"].lower()


def test_profile_assistance_requires_authentication(account_client: TestClient) -> None:
    response = account_client.post(ASSISTANCE)

    assert response.status_code == 401


def test_profile_assistance_is_not_available_to_companies(
    account_client: TestClient, account: Account
) -> None:
    company = account(COMPANY, "empresa")

    response = account_client.post(ASSISTANCE, headers=company)

    assert response.status_code == 403


def test_profile_assistance_returns_404_without_profile(
    account_client: TestClient, account: Account
) -> None:
    headers = account("agent-assist-no-profile@skillmatch.test")

    response = account_client.post(ASSISTANCE, headers=headers)

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
