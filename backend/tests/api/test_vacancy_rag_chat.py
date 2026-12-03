"""A-02: candidate chat only uses the selected published vacancy and shows its citation."""

from collections.abc import Callable

from fastapi.testclient import TestClient

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
COMPANY = "/api/v1/companies/me"
JOBS = "/api/v1/jobs"
PASSWORD = "correct horse battery staple"  # noqa: S105

Headers = dict[str, str]
Account = Callable[[str, str], Headers]


def _vacancy_body(*, status: str = "open") -> dict[str, object]:
    return {
        "title": "Backend Python Junior",
        "description": "Diseñar APIs REST con Python y FastAPI.",
        "seniority": "junior",
        "location": "Madrid",
        "work_mode": "hybrid",
        "contract_type": "full_time",
        "essential_skills": ["Python", "FastAPI"],
        "desirable_skills": ["PostgreSQL"],
        "status": status,
    }


def _create_account(account_client: TestClient, email: str, role: str) -> Headers:
    registered = account_client.post(
        REGISTER, json={"email": email, "password": PASSWORD, "role": role}
    )
    assert registered.status_code == 201, registered.text
    logged_in = account_client.post(LOGIN, json={"email": email, "password": PASSWORD})
    assert logged_in.status_code == 200, logged_in.text
    return {"Authorization": f"Bearer {logged_in.json()['access_token']}"}


def _create_company_and_vacancy(
    account_client: TestClient, *, status: str = "open"
) -> tuple[Headers, int]:
    company = _create_account(account_client, "company@rag.test", "empresa")
    created_company = account_client.post(
        COMPANY,
        json={"name": "Synthetic Labs", "description": "Synthetic company."},
        headers=company,
    )
    assert created_company.status_code == 201, created_company.text
    response = account_client.post(JOBS, json=_vacancy_body(status=status), headers=company)
    assert response.status_code == 201, response.text
    return company, response.json()["id"]


def test_candidate_can_ask_about_open_vacancy_and_sees_cited_source(
    account_client: TestClient,
) -> None:
    _, vacancy_id = _create_company_and_vacancy(account_client)
    candidate = _create_account(account_client, "candidate@rag.test", "talento")

    listed = account_client.get(f"{JOBS}/open", headers=candidate)
    assert listed.status_code == 200, listed.text
    assert [vacancy["id"] for vacancy in listed.json()] == [vacancy_id]

    response = account_client.post(
        f"{JOBS}/{vacancy_id}/chat",
        json={"question": "¿Qué competencias esenciales se requieren?"},
        headers=candidate,
    )

    assert response.status_code == 200, response.text
    answer = response.json()
    assert answer["grounded"] is True
    assert answer["citations"] == [
        {
            "source_id": f"vacancy:{vacancy_id}",
            "source_title": "Vacante: Backend Python Junior",
            "chunk_id": f"vacancy:{vacancy_id}",
        }
    ]
    assert "Python" in answer["answer"]


def test_chat_hides_closed_vacancies_and_rejects_non_candidate_roles(
    account_client: TestClient,
) -> None:
    company, vacancy_id = _create_company_and_vacancy(account_client, status="closed")
    candidate = _create_account(account_client, "candidate-closed@rag.test", "talento")

    assert account_client.get(f"{JOBS}/open", headers=candidate).json() == []
    hidden = account_client.post(
        f"{JOBS}/{vacancy_id}/chat", json={"question": "Python"}, headers=candidate
    )
    denied = account_client.post(
        f"{JOBS}/{vacancy_id}/chat", json={"question": "Python"}, headers=company
    )

    assert hidden.status_code == 404
    assert denied.status_code == 403


def test_chat_rejects_missing_auth_and_questions_over_rag_limit(
    account_client: TestClient,
) -> None:
    _, vacancy_id = _create_company_and_vacancy(account_client)
    candidate = _create_account(account_client, "candidate-limit@rag.test", "talento")

    missing_auth = account_client.post(f"{JOBS}/{vacancy_id}/chat", json={"question": "Python"})
    too_long = account_client.post(
        f"{JOBS}/{vacancy_id}/chat",
        json={"question": "x" * 2001},
        headers=candidate,
    )

    assert missing_auth.status_code == 401
    assert too_long.status_code == 422
