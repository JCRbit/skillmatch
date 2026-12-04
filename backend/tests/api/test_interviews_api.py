"""Candidate interview API: preparation, feedback and explicit human review (A-05)."""

from typing import Any, Protocol, cast

import pytest
from fastapi.testclient import TestClient

from tests.api.conftest import UserStore

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
PREPARE = "/api/v1/interviews/prepare"
FEEDBACK = "/api/v1/interviews/feedback"
REVIEW = "/api/v1/interviews/review"

PASSWORD = "correct horse battery staple"  # noqa: S105
ANA = "interview-ana@skillmatch.test"
COMPANY = "interview-company@skillmatch.test"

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
def ana(account: Account) -> Headers:
    return account(ANA)


def prepare_questions(account_client: TestClient, headers: Headers) -> dict[str, Any]:
    response = account_client.post(PREPARE, json={"role_id": "backend"}, headers=headers)
    assert response.status_code == 200, response.text
    return cast(dict[str, Any], response.json())


def test_prepare_interview_returns_versioned_questions(
    account_client: TestClient, ana: Headers
) -> None:
    body = prepare_questions(account_client, ana)

    assert body["role_id"] == "backend"
    assert body["profile_version"] >= 1
    assert body["taxonomy_version"] >= 1
    assert body["questions"]
    assert all(question["question_id"] for question in body["questions"])
    assert all(question["text"] for question in body["questions"])


def test_feedback_returns_unreviewed_draft_without_verified_claims(
    account_client: TestClient, ana: Headers
) -> None:
    prepared = prepare_questions(account_client, ana)
    answers = {
        question["question_id"]: (
            "He desarrollado una API con Python y FastAPI, "
            "incluyendo pruebas automatizadas y persistencia de datos."
        )
        for question in prepared["questions"]
    }

    response = account_client.post(
        FEEDBACK,
        json={"role_id": "backend", "answers": answers},
        headers=ana,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["reviewed"] is False
    assert body["result_accepted"] is False
    assert body["feedback"]["claims"]
    assert all(not claim["verified"] for claim in body["feedback"]["claims"])
    assert all(claim["evidence"] for claim in body["feedback"]["claims"])


def test_explicit_approval_accepts_the_interview_result(
    account_client: TestClient, ana: Headers
) -> None:
    prepared = prepare_questions(account_client, ana)
    answers = {
        question["question_id"]: (
            "He desarrollado una API con Python y FastAPI, "
            "incluyendo pruebas automatizadas y persistencia de datos."
        )
        for question in prepared["questions"]
    }

    response = account_client.post(
        REVIEW,
        json={"role_id": "backend", "answers": answers, "approved": True},
        headers=ana,
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["reviewed"] is True
    assert body["result_accepted"] is True


def test_unknown_question_id_is_rejected(account_client: TestClient, ana: Headers) -> None:
    response = account_client.post(
        FEEDBACK,
        json={
            "role_id": "backend",
            "answers": {"not-a-real-question": "Esta respuesta no corresponde a ninguna pregunta."},
        },
        headers=ana,
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "http_422"


def test_interview_requires_candidate_authentication(account_client: TestClient) -> None:
    response = account_client.post(PREPARE, json={"role_id": "backend"})

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")


def test_interview_is_not_available_to_company_users(
    account_client: TestClient, account: Account
) -> None:
    company = account(COMPANY, role="empresa")

    response = account_client.post(
        PREPARE,
        json={"role_id": "backend"},
        headers=company,
    )

    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/problem+json")
