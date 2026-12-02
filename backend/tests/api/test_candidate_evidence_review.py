"""Evidence review API (S-07, US-03).

Each signal can be confirmed, corrected, or withdrawn, and every review leaves an audit trail.
"""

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

PASSWORD = "correct horse battery staple"  # noqa: S105
ANA = "ana@skillmatch.test"
BEA = "bea@skillmatch.test"

Headers = dict[str, str]
Account = Callable[[str], Headers]

PROFILE_BODY = {
    "display_name": "Ana Dev",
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
    def _account(email: str) -> Headers:
        if user_store.get(email) is None:
            created = account_client.post(
                REGISTER, json={"email": email, "password": PASSWORD, "role": "talento"}
            )
            assert created.status_code == 201, created.text
        login = account_client.post(LOGIN, json={"email": email, "password": PASSWORD})
        assert login.status_code == 200, login.text
        return _bearer(login.json()["access_token"])

    return _account


@pytest.fixture
def ana(account: Account, account_client: TestClient) -> Headers:
    headers = account(ANA)
    res = account_client.post(PROFILE, json=PROFILE_BODY, headers=headers)
    assert res.status_code == 201, res.text
    return headers


@pytest.fixture
def bea(account: Account, account_client: TestClient) -> Headers:
    headers = account(BEA)
    body = {**PROFILE_BODY, "display_name": "Bea Dev"}
    res = account_client.post(PROFILE, json=body, headers=headers)
    assert res.status_code == 201, res.text
    return headers


def _create_project(account_client: TestClient, headers: Headers) -> dict[str, Any]:
    res = account_client.post(PROJECTS, json=PROJECT_BODY, headers=headers)
    assert res.status_code == 201, res.text
    data: dict[str, Any] = res.json()
    return data


def test_evidence_confirm_correct_withdraw_leaves_audit_trail(
    account_client: TestClient, ana: Headers
) -> None:
    project = _create_project(account_client, ana)
    project_id = project["id"]
    evidences_url = f"{PROJECTS}/{project_id}/evidences"

    listed = account_client.get(evidences_url, headers=ana)
    assert listed.status_code == 200, listed.text
    evidences = listed.json()
    assert evidences
    python_ev = next(e for e in evidences if e["canonical_id"] == "python")
    assert python_ev["status"] == "proposed"

    # confirm
    confirm = account_client.patch(
        f"{evidences_url}/{python_ev['id']}",
        json={"action": "confirm"},
        headers=ana,
    )
    assert confirm.status_code == 200, confirm.text
    assert confirm.json()["status"] == "confirmed"

    # correct
    correct = account_client.patch(
        f"{evidences_url}/{python_ev['id']}",
        json={
            "action": "correct",
            "skill_label": "Python (backend)",
            "note": "Uso principal en APIs",
        },
        headers=ana,
    )
    assert correct.status_code == 200, correct.text
    corrected = correct.json()
    assert corrected["status"] == "corrected"
    assert corrected["skill_label"] == "Python (backend)"
    assert corrected["note"] == "Uso principal en APIs"

    # withdraw
    withdraw = account_client.patch(
        f"{evidences_url}/{python_ev['id']}",
        json={"action": "withdraw", "note": "No quiero mostrarla"},
        headers=ana,
    )
    assert withdraw.status_code == 200, withdraw.text
    assert withdraw.json()["status"] == "withdrawn"

    # audit trail
    audit = account_client.get(f"{evidences_url}/{python_ev['id']}/audit", headers=ana)
    assert audit.status_code == 200, audit.text
    actions = [item["action"] for item in audit.json()]
    assert actions == ["confirm", "correct", "withdraw"]
    entries = audit.json()
    assert entries[0]["from_status"] == "proposed"
    assert entries[0]["to_status"] == "confirmed"
    assert entries[-1]["to_status"] == "withdrawn"

    # The API exposes only whether a note existed, never its contents.
    assert entries[1]["before"]["note_present"] is False
    assert entries[1]["after"]["note_present"] is True
    assert entries[-1]["before"]["note_present"] is True
    assert entries[-1]["after"]["note_present"] is True

    for entry in entries:
        for snapshot_name in ("before", "after"):
            assert "note" not in entry[snapshot_name]

    assert "Uso principal en APIs" not in audit.text
    assert "No quiero mostrarla" not in audit.text


def test_evidence_review_is_owner_scoped(
    account_client: TestClient, ana: Headers, bea: Headers
) -> None:
    project = _create_project(account_client, ana)
    project_id = project["id"]
    evidences = account_client.get(f"{PROJECTS}/{project_id}/evidences", headers=ana).json()
    evidence_id = evidences[0]["id"]

    res = account_client.patch(
        f"{PROJECTS}/{project_id}/evidences/{evidence_id}",
        json={"action": "confirm"},
        headers=bea,
    )
    assert_problem(res, status=404, code="not_found")

    audit = account_client.get(
        f"{PROJECTS}/{project_id}/evidences/{evidence_id}/audit", headers=bea
    )
    assert_problem(audit, status=404, code="not_found")


def test_correct_action_requires_correction_field(account_client: TestClient, ana: Headers) -> None:
    project = _create_project(account_client, ana)
    project_id = project["id"]
    evidences = account_client.get(f"{PROJECTS}/{project_id}/evidences", headers=ana).json()
    evidence_id = evidences[0]["id"]

    res = account_client.patch(
        f"{PROJECTS}/{project_id}/evidences/{evidence_id}",
        json={"action": "correct"},
        headers=ana,
    )
    assert_problem(res, status=422, code="validation_error")


def test_evidence_correct_rejects_unknown_canonical_id(
    account_client: TestClient, ana: Headers
) -> None:
    project = _create_project(account_client, ana)
    project_id = project["id"]
    evidences = account_client.get(f"{PROJECTS}/{project_id}/evidences", headers=ana).json()
    evidence_id = evidences[0]["id"]

    response = account_client.patch(
        f"{PROJECTS}/{project_id}/evidences/{evidence_id}",
        json={"action": "correct", "canonical_id": "not-a-real-skill"},
        headers=ana,
    )
    assert_problem(response, status=422, code="evidence_canonical_skill_not_found")


def test_evidence_correct_rejects_duplicate_canonical_in_project(
    account_client: TestClient, ana: Headers
) -> None:
    project = _create_project(account_client, ana)
    project_id = project["id"]
    evidences = account_client.get(f"{PROJECTS}/{project_id}/evidences", headers=ana).json()
    python_ev = next(e for e in evidences if e["canonical_id"] == "python")

    response = account_client.patch(
        f"{PROJECTS}/{project_id}/evidences/{python_ev['id']}",
        json={
            "action": "correct",
            "canonical_id": "fastapi",
            "skill_label": "Wrong Label",
        },
        headers=ana,
    )
    # fastapi already exists in this project -> conflict
    assert_problem(response, status=409, code="evidence_canonical_id_conflict")


def test_evidence_correct_sets_label_from_taxonomy(
    account_client: TestClient, ana: Headers
) -> None:
    project = _create_project(account_client, ana)
    project_id = project["id"]
    evidences = account_client.get(f"{PROJECTS}/{project_id}/evidences", headers=ana).json()
    python_ev = next(e for e in evidences if e["canonical_id"] == "python")

    response = account_client.patch(
        f"{PROJECTS}/{project_id}/evidences/{python_ev['id']}",
        json={"action": "correct", "canonical_id": "typescript", "skill_label": "Wrong Label"},
        headers=ana,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["canonical_id"] == "typescript"
    # label resolved from taxonomy, not the user-supplied wrong label
    assert body["skill_label"] == "Programaci\u00f3n con TypeScript"
    assert body["status"] == "corrected"


def test_evidence_correct_duplicate_canonical_returns_conflict(
    account_client: TestClient, ana: Headers
) -> None:
    project = _create_project(account_client, ana)
    project_id = project["id"]
    evidences = account_client.get(f"{PROJECTS}/{project_id}/evidences", headers=ana).json()
    python_ev = next(e for e in evidences if e["canonical_id"] == "python")

    response = account_client.patch(
        f"{PROJECTS}/{project_id}/evidences/{python_ev['id']}",
        json={"action": "correct", "canonical_id": "postgresql"},
        headers=ana,
    )
    assert_problem(response, status=409, code="evidence_canonical_id_conflict")


def test_evidence_note_can_be_cleared_and_omitted_note_is_preserved(
    account_client: TestClient, ana: Headers
) -> None:
    project = _create_project(account_client, ana)
    project_id = project["id"]
    evidences = account_client.get(f"{PROJECTS}/{project_id}/evidences", headers=ana).json()
    python_ev = next(e for e in evidences if e["canonical_id"] == "python")
    evidence_url = f"{PROJECTS}/{project_id}/evidences/{python_ev['id']}"

    # Set a note.
    created = account_client.patch(
        evidence_url,
        json={"action": "correct", "note": "nota privada de prueba"},
        headers=ana,
    )
    assert created.status_code == 200, created.text
    assert created.json()["note"] == "nota privada de prueba"

    # Omitting note must preserve its current value.
    preserved = account_client.patch(
        evidence_url,
        json={"action": "confirm"},
        headers=ana,
    )
    assert preserved.status_code == 200, preserved.text
    assert preserved.json()["note"] == "nota privada de prueba"

    # Explicit null must clear it, even when no other correction field changes.
    cleared = account_client.patch(
        evidence_url,
        json={"action": "correct", "note": None},
        headers=ana,
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["note"] is None

    audit = account_client.get(f"{evidence_url}/audit", headers=ana)
    assert audit.status_code == 200, audit.text

    entries = audit.json()
    assert len(entries) == 3
    assert entries[0]["after"]["note_present"] is True
    assert entries[1]["before"]["note_present"] is True
    assert entries[1]["after"]["note_present"] is True
    assert entries[2]["before"]["note_present"] is True
    assert entries[2]["after"]["note_present"] is False

    for entry in entries:
        for snapshot_name in ("before", "after"):
            assert "note" not in entry[snapshot_name]

    assert "nota privada de prueba" not in audit.text


def test_pending_evidence_removed_when_no_longer_detected(
    account_client: TestClient, ana: Headers
) -> None:
    project = _create_project(account_client, ana)
    project_id = project["id"]
    evidences_url = f"{PROJECTS}/{project_id}/evidences"

    evidences = account_client.get(evidences_url, headers=ana).json()
    python_ev = next(e for e in evidences if e["canonical_id"] == "python")
    fastapi_ev = next(e for e in evidences if e["canonical_id"] == "fastapi")
    docker_ev = next(e for e in evidences if e["canonical_id"] == "docker")
    postgresql_ev = next(e for e in evidences if e["canonical_id"] == "postgresql")
    assert python_ev["status"] == "proposed"
    assert fastapi_ev["status"] == "proposed"
    assert docker_ev["status"] == "proposed"
    assert postgresql_ev["status"] == "proposed"

    # Confirm FastAPI: reviewed evidence preserved even if no longer detected.
    confirmed = account_client.patch(
        f"{evidences_url}/{fastapi_ev['id']}",
        json={"action": "confirm"},
        headers=ana,
    )
    assert confirmed.status_code == 200, confirmed.text

    # Correct Docker -> Redis: corrected evidence preserved even if no longer detected.
    corrected = account_client.patch(
        f"{evidences_url}/{docker_ev['id']}",
        json={"action": "correct", "canonical_id": "redis"},
        headers=ana,
    )
    assert corrected.status_code == 200, corrected.text
    assert corrected.json()["canonical_id"] == "redis"
    assert corrected.json()["status"] == "corrected"

    # Withdraw PostgreSQL: withdrawn evidence preserved even if no longer detected.
    withdrawn = account_client.patch(
        f"{evidences_url}/{postgresql_ev['id']}",
        json={"action": "withdraw"},
        headers=ana,
    )
    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["status"] == "withdrawn"

    # Remove all previously detected skills from text/stack; detect a different one.
    updated = account_client.patch(
        f"{PROJECTS}/{project_id}",
        json={
            "description": "Construí una interfaz web con React.",
            "stack": ["React"],
        },
        headers=ana,
    )
    assert updated.status_code == 200, updated.text

    evidences_after = account_client.get(evidences_url, headers=ana).json()
    by_id = {e["canonical_id"]: e for e in evidences_after}

    assert "python" not in by_id  # stale proposed evidence removed
    assert "fastapi" in by_id
    assert by_id["fastapi"]["status"] == "confirmed"
    assert "redis" in by_id
    assert by_id["redis"]["status"] == "corrected"
    assert "postgresql" in by_id
    assert by_id["postgresql"]["status"] == "withdrawn"
    assert "react" in by_id
