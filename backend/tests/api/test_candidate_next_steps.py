"""F-10: candidate next steps generated from vacancy-specific fit-card gaps."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.api.conftest import UserStore

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
PROFILE = "/api/v1/candidates/me"
PROJECTS = "/api/v1/candidates/me/projects"
COMPANIES_ME = "/api/v1/companies/me"
JOBS = "/api/v1/jobs"
NEXT_STEPS = "/api/v1/candidates/me/vacancies/{vacancy_id}/next-steps"

PASSWORD = "correct horse battery staple"  # noqa: S105

Headers = dict[str, str]
Account = Callable[[str, str], Headers]

PROFILE_BODY = {
    "display_name": "Junior Developer",
    "summary": "Junior backend developer.",
    "city": "Madrid",
    "languages": ["es"],
}

PROJECT_BODY = {
    "name": "API de Tareas",
    "description": "Construí una API con Python y FastAPI, usando PostgreSQL y Docker.",
    "role": "Backend Developer",
    "stack": ["Python", "FastAPI", "PostgreSQL"],
    "source_type": "manual",
    "source_url": "https://github.com/example-skillmatch/demo",
    "project_date": "2026-03-01",
}


def assert_problem(response: Response, *, status: int, code: str) -> dict[str, Any]:
    body: dict[str, Any] = response.json()
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/problem+json")
    assert body["code"] == code
    return body


def _bearer(token: str) -> Headers:
    return {"Authorization": f"Bearer {token}"}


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
        return _bearer(login.json()["access_token"])

    return _account


@pytest.fixture
def candidate(account: Account, account_client: TestClient) -> Headers:
    headers = account("candidate-f10@skillmatch.test", "talento")
    created = account_client.post(PROFILE, json=PROFILE_BODY, headers=headers)
    assert created.status_code == 201, created.text
    return headers


@pytest.fixture
def open_vacancy(account: Account, account_client: TestClient) -> int:
    headers = account("company-f10@skillmatch.test", "empresa")

    company = account_client.post(
        COMPANIES_ME,
        json={
            "name": "F10 Tech",
            "description": "Empresa de producto.",
            "website": "https://f10-tech.test",
            "location": "Madrid",
        },
        headers=headers,
    )
    assert company.status_code == 201, company.text

    vacancy = account_client.post(
        JOBS,
        json={
            "title": "Backend Junior",
            "description": "Rol backend para producto.",
            "seniority": "junior",
            "location": "Madrid",
            "work_mode": "hybrid",
            "contract_type": "full_time",
            "salary_min": 22000,
            "salary_max": 28000,
            "salary_currency": "EUR",
            "essential_skills": ["Python", "SQL", "Docker"],
            "desirable_skills": ["FastAPI"],
            "status": "open",
        },
        headers=headers,
    )
    assert vacancy.status_code == 201, vacancy.text
    vacancy_id: int = vacancy.json()["id"]
    return vacancy_id


def test_candidate_receives_three_actionable_steps(
    account_client: TestClient,
    candidate: Headers,
    open_vacancy: int,
) -> None:
    response = account_client.get(
        NEXT_STEPS.format(vacancy_id=open_vacancy),
        headers=candidate,
    )

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["vacancy_id"] == open_vacancy
    assert body["requested_step_count"] == 3
    assert body["is_complete"] is True
    assert len(body["steps"]) == 3
    assert body["rule_version"]
    assert body["fit_card_rule_version"]

    for step in body["steps"]:
        assert step["step_id"]
        assert step["requirement"]
        assert step["action"]
        assert step["rationale"]
        assert step["evidence_to_generate"]

    assert "candidate_id" not in body
    assert all("candidate_id" not in step for step in body["steps"])


def test_next_steps_requires_candidate_profile(
    account_client: TestClient,
    account: Account,
    open_vacancy: int,
) -> None:
    headers = account("candidate-without-profile-f10@skillmatch.test", "talento")

    response = account_client.get(
        NEXT_STEPS.format(vacancy_id=open_vacancy),
        headers=headers,
    )

    assert_problem(response, status=404, code="candidate_profile_not_found")


def test_next_steps_rejects_missing_or_closed_vacancy(
    account_client: TestClient,
    candidate: Headers,
    open_vacancy: int,
    account: Account,
) -> None:
    missing = account_client.get(
        NEXT_STEPS.format(vacancy_id=999999),
        headers=candidate,
    )
    assert_problem(missing, status=404, code="not_found")

    company = account("company-f10@skillmatch.test", "empresa")
    closed = account_client.patch(
        f"{JOBS}/{open_vacancy}",
        json={"status": "closed"},
        headers=company,
    )
    assert closed.status_code == 200, closed.text

    response = account_client.get(
        NEXT_STEPS.format(vacancy_id=open_vacancy),
        headers=candidate,
    )
    assert_problem(response, status=404, code="not_found")


def test_company_cannot_access_candidate_next_steps(
    account_client: TestClient,
    account: Account,
    open_vacancy: int,
) -> None:
    company = account("company-role-f10@skillmatch.test", "empresa")

    response = account_client.get(
        NEXT_STEPS.format(vacancy_id=open_vacancy),
        headers=company,
    )

    assert_problem(response, status=403, code="permission_denied")


def test_next_steps_use_only_the_authenticated_candidates_evidence(
    account_client: TestClient,
    account: Account,
    open_vacancy: int,
) -> None:
    ana = account("ana-f10@skillmatch.test", "talento")
    bea = account("bea-f10@skillmatch.test", "talento")

    for headers, display_name in ((ana, "Ana Dev"), (bea, "Bea Dev")):
        created = account_client.post(
            PROFILE,
            json={**PROFILE_BODY, "display_name": display_name},
            headers=headers,
        )
        assert created.status_code == 201, created.text

    project = account_client.post(PROJECTS, json=PROJECT_BODY, headers=ana)
    assert project.status_code == 201, project.text

    ana_plan = account_client.get(
        NEXT_STEPS.format(vacancy_id=open_vacancy),
        headers=ana,
    )
    bea_plan = account_client.get(
        NEXT_STEPS.format(vacancy_id=open_vacancy),
        headers=bea,
    )

    assert ana_plan.status_code == 200, ana_plan.text
    assert bea_plan.status_code == 200, bea_plan.text

    ana_python = next(step for step in ana_plan.json()["steps"] if step["requirement"] == "Python")
    bea_python = next(step for step in bea_plan.json()["steps"] if step["requirement"] == "Python")

    assert ana_python["previous_state"] == "partial"
    assert bea_python["previous_state"] == "pending"


@pytest.mark.parametrize(
    ("baseline_profile", "counterfactual_profile", "scenario"),
    [
        (
            {"display_name": "Junior Developer"},
            {"display_name": "María López"},
            "name",
        ),
        (
            {"summary": "Soy desarrollador junior de backend."},
            {"summary": "Soy desarrolladora junior de backend."},
            "gender",
        ),
        (
            {"summary": "Estudio informática en la Universidad Ejemplo."},
            {"summary": "Estudio informática en la Universidad de Barcelona."},
            "university",
        ),
        (
            {"city": "Madrid"},
            {"city": "Barcelona"},
            "city_proxy",
        ),
        (
            {"languages": ["es"]},
            {"languages": ["ca", "es", "en"]},
            "language_proxy",
        ),
    ],
    ids=["name", "gender", "university", "city-proxy", "language-proxy"],
)
def test_e04_profile_counterfactuals_do_not_change_next_steps(
    account_client: TestClient,
    candidate: Headers,
    open_vacancy: int,
    baseline_profile: dict[str, Any],
    counterfactual_profile: dict[str, Any],
    scenario: str,
) -> None:
    """Changing one non-relevant personal attribute must not alter next steps."""
    url = NEXT_STEPS.format(vacancy_id=open_vacancy)

    baseline_update = account_client.patch(
        PROFILE,
        json=baseline_profile,
        headers=candidate,
    )
    assert baseline_update.status_code == 200, baseline_update.text

    baseline = account_client.get(url, headers=candidate)
    assert baseline.status_code == 200, baseline.text

    counterfactual_update = account_client.patch(
        PROFILE,
        json=counterfactual_profile,
        headers=candidate,
    )
    assert counterfactual_update.status_code == 200, counterfactual_update.text

    counterfactual = account_client.get(url, headers=candidate)
    assert counterfactual.status_code == 200, counterfactual.text

    baseline_body = baseline.json()
    counterfactual_body = counterfactual.json()

    assert (
        counterfactual_body["fit_card_rule_version"] == (baseline_body["fit_card_rule_version"])
    ), scenario
    assert counterfactual_body["rule_version"] == baseline_body["rule_version"], scenario
    assert counterfactual_body["steps"] == baseline_body["steps"], scenario
