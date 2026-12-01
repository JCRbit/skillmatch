"""B-08 must not change what already worked (S-06, S-07, B-05, B-06, authentication).

The dedicated suites of those tasks keep running unchanged; this module adds the cross-checks that
only make sense now that every sensitive operation is audited and every deletion is cascaded by
hand: the same requests still return the same answers, and the audit trail is *additional* to the
existing evidence history, not a replacement.
"""

from typing import Any

from fastapi.testclient import TestClient

from skillmatch.modules.audit import AuditAction
from skillmatch.modules.candidates.projection import ALLOWED_FIELDS, ProjectionStage
from tests.api.b08_support import (
    CANDIDATES,
    LOGIN,
    PASSWORD,
    PROFILE,
    PROJECT_BODY,
    PROJECTS,
    REGISTER,
    Factory,
    create_profile,
    events,
    profile_id,
    share_everything,
    sign_in,
)

ANA = "compat.ana@skillmatch.test"
HR = "compat.hr@skillmatch.test"


# --------------------------------------------------------------------------- S-06 and S-07
def test_the_project_and_evidence_flow_keeps_its_contract_and_its_own_history(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)

    created = account_client.post(PROJECTS, json=PROJECT_BODY, headers=headers)
    assert created.status_code == 201, created.text
    project = created.json()
    assert project["name"] == PROJECT_BODY["name"]
    assert account_client.get(f"{PROJECTS}/{project['id']}", headers=headers).status_code == 200
    patched = account_client.patch(
        f"{PROJECTS}/{project['id']}", json={"role": "Tech Lead"}, headers=headers
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["role"] == "Tech Lead"

    evidences_url = f"{PROJECTS}/{project['id']}/evidences"
    listed = account_client.get(evidences_url, headers=headers).json()
    evidence = next(e for e in listed if e["canonical_id"] == "python")
    for body, expected in (
        ({"action": "confirm"}, "confirmed"),
        ({"action": "correct", "note": "Uso principal en APIs"}, "corrected"),
        ({"action": "withdraw"}, "withdrawn"),
    ):
        url = f"{evidences_url}/{evidence['id']}"
        response = account_client.patch(url, json=body, headers=headers)
        assert response.status_code == 200, response.text
        assert response.json()["status"] == expected

    own_history = account_client.get(f"{evidences_url}/{evidence['id']}/audit", headers=headers)
    assert [item["action"] for item in own_history.json()] == ["confirm", "correct", "withdraw"]
    assert len(events(account_db, AuditAction.EVIDENCE_REVIEWED)) == 3

    assert account_client.delete(f"{PROJECTS}/{project['id']}", headers=headers).status_code == 204
    assert account_client.get(f"{PROJECTS}/{project['id']}", headers=headers).status_code == 404


def test_a_project_belongs_to_its_owner_only(
    account_client: TestClient, account_db: Factory
) -> None:
    ana = sign_in(account_client, ANA)
    create_profile(account_client, ana)
    project_id = account_client.post(PROJECTS, json=PROJECT_BODY, headers=ana).json()["id"]
    bea = sign_in(account_client, "compat.bea@skillmatch.test")
    create_profile(account_client, bea, "Bea Dev")

    assert account_client.get(f"{PROJECTS}/{project_id}", headers=bea).status_code == 404
    assert account_client.delete(f"{PROJECTS}/{project_id}", headers=bea).status_code == 404
    assert account_client.get(f"{PROJECTS}/{project_id}", headers=ana).status_code == 200
    assert events(account_db, AuditAction.PROJECT_DELETED) == []  # a refused delete leaves no event


# --------------------------------------------------------------------------- B-05 and B-06
def test_the_projection_still_contains_only_allowlisted_fields(
    account_client: TestClient, account_db: Factory
) -> None:
    ana = sign_in(account_client, ANA)
    create_profile(account_client, ana)
    skill = {"name": "Python", "level": "advanced"}
    account_client.post(f"{PROFILE}/skills", json=skill, headers=ana)
    share_everything(account_client, ana)
    company = sign_in(account_client, HR, "empresa")

    body: dict[str, Any] = account_client.get(
        f"{CANDIDATES}/{profile_id(account_db)}", headers=company
    ).json()

    assert set(body) <= ALLOWED_FIELDS[ProjectionStage.DISCOVERY]
    assert "id" not in body
    assert "email" not in body


def test_only_a_company_can_read_a_projection_and_a_candidate_still_gets_403(
    account_client: TestClient, account_db: Factory
) -> None:
    ana = sign_in(account_client, ANA)
    create_profile(account_client, ana)
    share_everything(account_client, ana)

    own = account_client.get(f"{CANDIDATES}/{profile_id(account_db)}", headers=ana)

    assert own.status_code == 403
    assert events(account_db, AuditAction.PROJECTION_VIEWED) == []


# --------------------------------------------------------------------------- authentication
def test_authentication_contracts_are_unchanged(account_client: TestClient) -> None:
    email = "compat.auth@skillmatch.test"
    registered = account_client.post(
        REGISTER, json={"email": email, "password": PASSWORD, "role": "talento"}
    )
    duplicate = account_client.post(
        REGISTER, json={"email": email, "password": PASSWORD, "role": "talento"}
    )
    login = account_client.post(LOGIN, json={"email": email, "password": PASSWORD})
    wrong = account_client.post(LOGIN, json={"email": email, "password": "wrong password"})
    stranger = {"email": "who@skillmatch.test", "password": PASSWORD}
    unknown = account_client.post(LOGIN, json=stranger)

    assert registered.status_code == 201
    assert duplicate.status_code == 409
    assert login.status_code == 200
    assert {"access_token", "token_type"} <= set(login.json())
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()  # no way to tell a wrong password from an unknown email


def test_deleting_a_profile_keeps_the_account_and_allows_a_fresh_profile(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    old_id = profile_id(account_db)
    company = sign_in(account_client, HR, "empresa")

    assert account_client.delete(PROFILE, headers=headers).status_code == 204
    again = account_client.post(PROFILE, json={"display_name": "Ana Nueva"}, headers=headers)

    assert account_client.post(LOGIN, json={"email": ANA, "password": PASSWORD}).status_code == 200
    assert again.status_code == 201, again.text
    share_everything(account_client, headers)
    new_id = profile_id(account_db, "Ana Nueva")
    assert account_client.get(f"{CANDIDATES}/{new_id}", headers=company).status_code == 200
    if new_id != old_id:
        assert account_client.get(f"{CANDIDATES}/{old_id}", headers=company).status_code == 404
