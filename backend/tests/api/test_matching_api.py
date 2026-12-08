"""M-02 API persistence, directional access, coverage and freshness behavior."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
PROFILE = "/api/v1/candidates/me"
COMPANY = "/api/v1/companies/me"
JOBS = "/api/v1/jobs"
MATCHES = "/api/v1/matches"

PASSWORD = "correct horse battery staple"  # noqa: S105

Headers = dict[str, str]
Account = Callable[[str, str], Headers]


@pytest.fixture
def account(account_client: TestClient) -> Account:
    """Register and authenticate a synthetic user of either product role."""

    def _account(email: str, role: str) -> Headers:
        created = account_client.post(
            REGISTER, json={"email": email, "password": PASSWORD, "role": role}
        )
        assert created.status_code == 201, created.text
        logged_in = account_client.post(LOGIN, json={"email": email, "password": PASSWORD})
        assert logged_in.status_code == 200, logged_in.text
        return {"Authorization": f"Bearer {logged_in.json()['access_token']}"}

    return _account


def _candidate(
    client: TestClient,
    account: Account,
    *,
    email: str = "candidate@skillmatch.test",
    discoverable: bool = True,
    skill: str = "Python",
) -> tuple[Headers, int]:
    """Create a synthetic candidate profile, skill, and optional discovery consent."""
    headers = account(email, "talento")
    response = client.post(
        PROFILE,
        json={
            "display_name": "Candidate Pseudonym",
            "summary": "Junior developer with project experience.",
            "city": "Madrid",
            "languages": ["es"],
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    declared = client.post(
        f"{PROFILE}/skills",
        json={"name": skill, "level": "intermediate"},
        headers=headers,
    )
    assert declared.status_code == 201, declared.text
    if discoverable:
        consent = client.put(
            f"{PROFILE}/consents/discovery",
            json={"granted": True},
            headers=headers,
        )
        assert consent.status_code == 200, consent.text
    return headers, declared.json()["id"]


def _company(account: Account, *, email: str = "company@skillmatch.test") -> Headers:
    """Create and authenticate a synthetic company account."""
    return account(email, "empresa")


def _vacancy(
    client: TestClient,
    headers: Headers,
    *,
    essential: list[str] | None = None,
    desirable: list[str] | None = None,
) -> int:
    """Create one open synthetic vacancy and return its identifier."""
    response = client.post(
        JOBS,
        json={
            "title": "Junior Backend Developer",
            "description": "Build and maintain a small API.",
            "seniority": "junior",
            "location": "Madrid",
            "work_mode": "remote",
            "contract_type": "full_time",
            "essential_skills": essential or [],
            "desirable_skills": desirable or [],
            "status": "open",
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    vacancy_id = response.json().get("id")
    assert isinstance(vacancy_id, int)
    return vacancy_id


def _create_company_profile(client: TestClient, headers: Headers) -> None:
    response = client.post(COMPANY, json={"name": "Synthetic Labs"}, headers=headers)
    assert response.status_code == 201, response.text


def test_company_and_candidate_use_one_persisted_explainable_result(
    account_client: TestClient, account: Account
) -> None:
    candidate, _ = _candidate(account_client, account)
    company = _company(account)
    _create_company_profile(account_client, company)
    vacancy_id = _vacancy(account_client, company, essential=["Python"], desirable=["SQL"])

    company_view = account_client.get(
        f"{MATCHES}/vacancies/{vacancy_id}/candidates", headers=company
    )
    assert company_view.status_code == 200, company_view.text
    rows = company_view.json()
    assert len(rows) == 1
    assert rows[0]["profile"]["display_name"] == "Candidate Pseudonym"
    company_match = rows[0]["match"]
    card = company_match["fit_card"]
    assert card["evidence_coverage"] == {"numerator": 1, "denominator": 2, "ratio": 0.5}
    assert card["essential_results"][0]["state"] == "partial"
    assert card["desirable_results"][0]["state"] == "pending"
    assert card["objective_results"]
    assert "candidate@skillmatch.test" not in str(rows)
    assert "contact" not in str(rows).lower()

    candidate_view = account_client.get(f"{MATCHES}/me/vacancies", headers=candidate)
    assert candidate_view.status_code == 200, candidate_view.text
    opportunities = candidate_view.json()
    assert len(opportunities) == 1
    assert opportunities[0]["vacancy"]["title"] == "Junior Backend Developer"
    assert "company_id" not in opportunities[0]["vacancy"]
    assert opportunities[0]["match"]["run_id"] == company_match["run_id"]
    assert opportunities[0]["match"]["fit_card"] == card


def test_cross_functional_declaration_does_not_change_matching_inputs(
    account_client: TestClient, account: Account
) -> None:
    candidate, _ = _candidate(account_client, account, email="declaration@skillmatch.test")
    company = _company(account, email="declaration-company@skillmatch.test")
    _create_company_profile(account_client, company)
    vacancy_id = _vacancy(account_client, company, essential=["Python"], desirable=["SQL"])

    first = account_client.post(f"{MATCHES}/me/vacancies/{vacancy_id}/run", headers=candidate)
    assert first.status_code == 200, first.text

    declaration = account_client.put(
        f"{PROFILE}/cross-functional-declaration",
        json={
            "situation_response": "Organicé una actividad académica.",
            "collaboration_response": "Colaboré con otras personas y aprendí algo nuevo.",
        },
        headers=candidate,
    )
    assert declaration.status_code == 200, declaration.text

    second = account_client.post(f"{MATCHES}/me/vacancies/{vacancy_id}/run", headers=candidate)
    assert second.status_code == 200, second.text
    assert second.json()["run_id"] == first.json()["run_id"]
    assert (
        second.json()["fit_card"]["evidence_coverage"]
        == first.json()["fit_card"]["evidence_coverage"]
    )


def test_runs_are_reused_recomputed_and_marked_stale(
    account_client: TestClient, account: Account
) -> None:
    candidate, skill_id = _candidate(account_client, account, email="stale@skillmatch.test")
    company = _company(account, email="stale-company@skillmatch.test")
    _create_company_profile(account_client, company)
    vacancy_id = _vacancy(account_client, company, essential=["Python"])
    candidate_id = account_client.get(
        f"{MATCHES}/vacancies/{vacancy_id}/candidates", headers=company
    ).json()[0]["candidate_id"]
    run_url = f"{MATCHES}/vacancies/{vacancy_id}/candidates/{candidate_id}/run"

    first = account_client.post(run_url, headers=company)
    repeated = account_client.post(run_url, headers=company)
    forced = account_client.post(f"{run_url}?recompute=true", headers=company)
    assert first.status_code == repeated.status_code == forced.status_code == 200
    assert first.json()["run_id"] == repeated.json()["run_id"]
    assert forced.json()["run_id"] != first.json()["run_id"]

    updated = account_client.patch(
        f"{PROFILE}/skills/{skill_id}",
        json={"name": "Rust"},
        headers=candidate,
    )
    assert updated.status_code == 200, updated.text
    historical = account_client.get(f"{MATCHES}/runs/{first.json()['run_id']}", headers=candidate)
    assert historical.status_code == 200, historical.text
    assert historical.json()["is_stale"] is True

    outsider, _ = _candidate(
        account_client, account, email="outsider@skillmatch.test", discoverable=False
    )
    hidden_history = account_client.get(
        f"{MATCHES}/runs/{first.json()['run_id']}", headers=outsider
    )
    assert hidden_history.status_code == 404
    refreshed = account_client.post(f"{MATCHES}/me/vacancies/{vacancy_id}/run", headers=candidate)
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["run_id"] not in {first.json()["run_id"], forced.json()["run_id"]}


def test_empty_skill_requirements_have_no_coverage_ratio(
    account_client: TestClient, account: Account
) -> None:
    candidate, _ = _candidate(account_client, account, email="empty@skillmatch.test")
    company = _company(account, email="empty-company@skillmatch.test")
    _create_company_profile(account_client, company)
    vacancy_id = _vacancy(account_client, company)

    result = account_client.post(f"{MATCHES}/me/vacancies/{vacancy_id}/run", headers=candidate)

    assert result.status_code == 200, result.text
    assert result.json()["fit_card"]["evidence_coverage"] == {
        "numerator": 0,
        "denominator": 0,
        "ratio": None,
    }


def test_matching_hides_foreign_resources_and_requires_discovery_consent(
    account_client: TestClient, account: Account
) -> None:
    _candidate(
        account_client,
        account,
        email="private@skillmatch.test",
        discoverable=False,
    )
    owner = _company(account, email="owner@skillmatch.test")
    other = _company(account, email="other@skillmatch.test")
    _create_company_profile(account_client, owner)
    _create_company_profile(account_client, other)
    vacancy_id = _vacancy(account_client, owner, essential=["Python"])

    candidates = account_client.get(f"{MATCHES}/vacancies/{vacancy_id}/candidates", headers=owner)
    assert candidates.status_code == 200
    assert candidates.json() == []

    foreign_vacancy = account_client.get(
        f"{MATCHES}/vacancies/{vacancy_id}/candidates", headers=other
    )
    assert foreign_vacancy.status_code == 404


def test_closed_vacancy_makes_saved_run_stale_without_returning_it_as_current(
    account_client: TestClient, account: Account
) -> None:
    _candidate(account_client, account, email="closed@skillmatch.test")
    company = _company(account, email="closed-company@skillmatch.test")
    _create_company_profile(account_client, company)
    vacancy_id = _vacancy(account_client, company, essential=["Python"])
    candidates = account_client.get(
        f"{MATCHES}/vacancies/{vacancy_id}/candidates", headers=company
    ).json()
    candidate_id = candidates[0]["candidate_id"]
    run = account_client.post(
        f"{MATCHES}/vacancies/{vacancy_id}/candidates/{candidate_id}/run",
        headers=company,
    )
    assert run.status_code == 200

    closed = account_client.patch(
        f"{JOBS}/{vacancy_id}", json={"status": "closed"}, headers=company
    )
    assert closed.status_code == 200
    historical = account_client.get(f"{MATCHES}/runs/{run.json()['run_id']}", headers=company)
    assert historical.status_code == 200
    assert historical.json()["is_stale"] is True
    unavailable = account_client.get(
        f"{MATCHES}/vacancies/{vacancy_id}/candidates", headers=company
    )
    assert unavailable.status_code == 404
