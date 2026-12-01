"""Audit of sensitive actions (B-08, FR-018): coverage, content, atomicity and read protection.

Every test drives the public API against an in-memory database and then reads the audit table
directly. The matrix of operations covered here is documented in ``docs/AUDIT_AND_LIFECYCLE.md``.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from skillmatch.modules.audit import (
    AuditAction,
    AuditActor,
    AuditDetails,
    AuditEvent,
    AuditOutcome,
    AuditRecorder,
)
from skillmatch.modules.candidates.models import CandidateProfile, CandidateProject
from skillmatch.modules.companies.models import Company
from skillmatch.modules.jobs.models import Vacancy
from tests.api.b08_support import (
    AUDIT_EVENTS,
    COMPANIES,
    CONSENTS,
    JOBS,
    LOGIN,
    PASSWORD,
    PROFILE,
    PROJECT_BODY,
    PROJECTS,
    REGISTER,
    VISIBILITY,
    Factory,
    create_profile,
    events,
    profile_id,
    reference,
    rows,
    serialised_events,
    share_everything,
    sign_in,
    sign_in_admin,
)
from tests.api.conftest import UserStore

ANA = "audit.ana@skillmatch.test"
HR = "audit.hr@skillmatch.test"
ADMIN = "audit.admin@skillmatch.test"

COMPANY_BODY = {"name": "Acme Tech", "description": "Empresa de producto.", "location": "Madrid"}
VACANCY_BODY: dict[str, Any] = {
    "title": "Backend Junior",
    "description": "Rol backend para producto.",
    "seniority": "junior",
    "location": "Madrid",
    "work_mode": "hybrid",
    "contract_type": "full_time",
    "essential_skills": ["Python", "SQL"],
    "desirable_skills": ["Docker"],
    "status": "open",
}


# --------------------------------------------------------------------------- authentication
def test_registration_is_audited_without_the_email(
    account_client: TestClient, account_db: Factory, user_store: UserStore
) -> None:
    email = "audit.register@skillmatch.test"
    response = account_client.post(
        REGISTER, json={"email": email, "password": PASSWORD, "role": "talento"}
    )
    assert response.status_code == 201, response.text

    [event] = events(account_db, AuditAction.AUTH_REGISTERED)
    user = user_store.get(email)
    assert user is not None
    assert event.outcome == "success"
    assert event.actor_role == "talento"
    assert event.actor_ref == event.resource_ref == reference("user", user.id)
    assert event.details == {"registered_role": "talento"}
    assert email not in serialised_events(account_db)
    assert PASSWORD not in serialised_events(account_db)


def test_a_successful_login_is_audited_with_the_account_pseudonym(
    account_client: TestClient, account_db: Factory, user_store: UserStore
) -> None:
    sign_in(account_client, ANA)

    [event] = events(account_db, AuditAction.AUTH_LOGIN)
    user = user_store.get(ANA)
    assert user is not None
    assert (event.outcome, event.actor_role) == ("success", "talento")
    assert event.actor_ref == reference("user", user.id)
    assert event.details == {}


@pytest.mark.parametrize("case", ["unknown_email", "wrong_password", "inactive_account"])
def test_a_failed_login_is_audited_and_the_client_still_sees_one_generic_error(
    account_client: TestClient, account_db: Factory, user_store: UserStore, case: str
) -> None:
    sign_in(account_client, ANA)
    typed_email = "typed.by.the.client@skillmatch.test" if case == "unknown_email" else ANA
    typed_password = "a different password" if case != "inactive_account" else PASSWORD
    if case == "inactive_account":
        user_store.set_status(ANA, "suspended")

    response = account_client.post(LOGIN, json={"email": typed_email, "password": typed_password})

    assert response.status_code == 401
    [event] = events(account_db, AuditAction.AUTH_LOGIN_FAILED)
    assert event.outcome == "denied"
    expected_reason = "inactive_account" if case == "inactive_account" else "invalid_credentials"
    assert event.details == {"reason": expected_reason}
    if case == "unknown_email":
        assert event.actor_ref is None
    else:
        user = user_store.get(ANA)
        assert user is not None
        assert event.actor_ref == reference("user", user.id)
    trail = serialised_events(account_db)
    assert typed_password not in trail
    assert "typed.by.the.client" not in trail


def test_a_failed_login_writes_no_success_event(
    account_client: TestClient, account_db: Factory
) -> None:
    account_client.post(LOGIN, json={"email": "nobody@skillmatch.test", "password": PASSWORD})

    assert events(account_db, AuditAction.AUTH_LOGIN) == []


# --------------------------------------------------------------------------- candidate profile
def test_profile_creation_and_deletion_are_audited_and_survive_the_profile(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    candidate_id = profile_id(account_db)

    assert account_client.delete(PROFILE, headers=headers).status_code == 204

    [created] = events(account_db, AuditAction.PROFILE_CREATED)
    [deleted] = events(account_db, AuditAction.PROFILE_DELETED)
    expected_ref = reference("candidate_profile", candidate_id)
    assert created.resource_ref == deleted.resource_ref == expected_ref
    assert (created.actor_role, deleted.actor_role) == ("talento", "talento")
    assert rows(account_db, CandidateProfile) == []
    assert "Ana Dev" not in serialised_events(account_db)


def test_a_visibility_change_is_audited_only_when_something_changes(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    change = {"discoverable": True, "show_location": False}

    assert account_client.put(VISIBILITY, json=change, headers=headers).status_code == 200
    assert account_client.put(VISIBILITY, json=change, headers=headers).status_code == 200

    [event] = events(account_db, AuditAction.VISIBILITY_CHANGED)
    assert event.details == {"discoverable": True, "show_location": False}


def test_granting_and_withdrawing_consent_are_audited_with_the_purpose(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)

    for granted in (True, False):
        response = account_client.put(
            f"{CONSENTS}/skills", json={"granted": granted}, headers=headers
        )
        assert response.status_code == 200, response.text

    [granted_event] = events(account_db, AuditAction.CONSENT_GRANTED)
    [withdrawn_event] = events(account_db, AuditAction.CONSENT_WITHDRAWN)
    assert granted_event.details == {"purpose": "skills", "policy_version": "2026-11"}
    assert withdrawn_event.details == {"purpose": "skills", "policy_version": "2026-11"}
    assert granted_event.resource_ref == reference("candidate_profile", profile_id(account_db))


def test_repeating_a_consent_decision_does_not_add_events(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)

    for _ in range(3):
        account_client.put(f"{CONSENTS}/location", json={"granted": True}, headers=headers)
    account_client.put(f"{CONSENTS}/discovery", json={"granted": False}, headers=headers)

    assert len(events(account_db, AuditAction.CONSENT_GRANTED)) == 1
    assert events(account_db, AuditAction.CONSENT_WITHDRAWN) == []


def test_a_policy_version_typed_by_the_client_is_never_stored(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)

    response = account_client.put(
        f"{CONSENTS}/skills",
        json={"granted": True, "policy_version": "ana.garcia"},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    [event] = events(account_db, AuditAction.CONSENT_GRANTED)
    assert event.details["policy_version"] == "other"
    assert "ana.garcia" not in serialised_events(account_db)


# --------------------------------------------------------------------------- projects and evidences
def test_deleting_a_project_is_audited_without_its_content(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    created = account_client.post(PROJECTS, json=PROJECT_BODY, headers=headers)
    project_id = created.json()["id"]

    assert account_client.delete(f"{PROJECTS}/{project_id}", headers=headers).status_code == 204

    [event] = events(account_db, AuditAction.PROJECT_DELETED)
    assert event.resource_ref == reference("project", project_id)
    assert rows(account_db, CandidateProject) == []
    assert PROJECT_BODY["name"] not in serialised_events(account_db)


def test_an_evidence_review_is_audited_without_the_note_or_the_correction(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    project_id = account_client.post(PROJECTS, json=PROJECT_BODY, headers=headers).json()["id"]
    evidence = account_client.get(f"{PROJECTS}/{project_id}/evidences", headers=headers).json()[0]

    reviewed = account_client.patch(
        f"{PROJECTS}/{project_id}/evidences/{evidence['id']}",
        json={
            "action": "correct",
            "skill_label": "Texto corregido secreto",
            "note": "Nota privada del candidato",
        },
        headers=headers,
    )
    assert reviewed.status_code == 200, reviewed.text

    [event] = events(account_db, AuditAction.EVIDENCE_REVIEWED)
    assert event.details == {
        "review_action": "correct",
        "from_status": "proposed",
        "to_status": "corrected",
    }
    assert event.resource_ref == reference("evidence", evidence["id"])
    trail = serialised_events(account_db)
    assert "Texto corregido secreto" not in trail
    assert "Nota privada" not in trail


# --------------------------------------------------------------------------- projection
def test_reading_a_projection_is_audited_for_the_company(
    account_client: TestClient, account_db: Factory
) -> None:
    ana = sign_in(account_client, ANA)
    create_profile(account_client, ana)
    share_everything(account_client, ana)
    company = sign_in(account_client, HR, "empresa")
    candidate_id = profile_id(account_db)

    response = account_client.get(f"/api/v1/candidates/{candidate_id}", headers=company)

    assert response.status_code == 200, response.text
    [event] = events(account_db, AuditAction.PROJECTION_VIEWED)
    assert (event.outcome, event.actor_role) == ("success", "empresa")
    assert event.resource_ref == reference("candidate_profile", candidate_id)


def test_a_refused_projection_is_audited_and_answers_like_a_missing_profile(
    account_client: TestClient, account_db: Factory
) -> None:
    ana = sign_in(account_client, ANA)
    create_profile(account_client, ana)  # nothing shared
    company = sign_in(account_client, HR, "empresa")
    shared_but_hidden = profile_id(account_db)

    refused = account_client.get(f"/api/v1/candidates/{shared_but_hidden}", headers=company)
    missing = account_client.get("/api/v1/candidates/987654", headers=company)

    assert refused.status_code == missing.status_code == 404
    assert refused.json()["detail"] == missing.json()["detail"]
    denied = events(account_db, AuditAction.PROJECTION_VIEWED)
    assert [event.outcome for event in denied] == ["denied", "denied"]
    assert {tuple(event.details.items()) for event in denied} == {(("reason", "not_shared"),)}


# --------------------------------------------------------------------------- companies and jobs
def test_company_operations_are_audited(account_client: TestClient, account_db: Factory) -> None:
    company = sign_in(account_client, HR, "empresa")

    created = account_client.post(f"{COMPANIES}/me", json=COMPANY_BODY, headers=company)
    updated = account_client.patch(f"{COMPANIES}/me", json={"location": "Sevilla"}, headers=company)
    deleted = account_client.delete(f"{COMPANIES}/me", headers=company)
    assert (created.status_code, updated.status_code, deleted.status_code) == (201, 200, 204)

    wanted = [
        AuditAction.COMPANY_CREATED,
        AuditAction.COMPANY_UPDATED,
        AuditAction.COMPANY_DELETED,
    ]
    assert [e.action for e in events(account_db) if e.action.startswith("company.")] == [
        action.value for action in wanted
    ]
    assert rows(account_db, Company) == []
    assert "Acme Tech" not in serialised_events(account_db)


def test_vacancy_operations_are_audited(account_client: TestClient, account_db: Factory) -> None:
    company = sign_in(account_client, HR, "empresa")
    account_client.post(f"{COMPANIES}/me", json=COMPANY_BODY, headers=company)

    created = account_client.post(JOBS, json=VACANCY_BODY, headers=company)
    assert created.status_code == 201, created.text
    vacancy_id = created.json()["id"]
    updated = account_client.patch(
        f"{JOBS}/{vacancy_id}", json={"title": "Backend Senior"}, headers=company
    )
    assert updated.status_code == 200, updated.text
    assert account_client.delete(f"{JOBS}/{vacancy_id}", headers=company).status_code == 204

    actions = [e.action for e in events(account_db) if e.action.startswith("vacancy.")]
    assert actions == ["vacancy.created", "vacancy.updated", "vacancy.deleted"]
    assert {e.resource_ref for e in events(account_db) if e.action.startswith("vacancy.")} == {
        reference("vacancy", vacancy_id)
    }
    assert rows(account_db, Vacancy) == []
    assert "Backend Junior" not in serialised_events(account_db)


# --------------------------------------------------------------------------- atomicity
def test_if_the_event_cannot_be_staged_the_operation_is_not_applied(
    account_client: TestClient, account_db: Factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    account_client.put(f"{CONSENTS}/skills", json={"granted": True}, headers=headers)

    def broken(*_args: object, **_kwargs: object) -> AuditEvent:
        msg = "audit store unavailable"
        raise RuntimeError(msg)

    monkeypatch.setattr(AuditRecorder, "record", broken)

    withdrawn = account_client.put(f"{CONSENTS}/skills", json={"granted": False}, headers=headers)
    deleted = account_client.delete(PROFILE, headers=headers)
    monkeypatch.undo()

    assert withdrawn.status_code == deleted.status_code == 500
    consents = account_client.get(CONSENTS, headers=headers).json()["consents"]
    assert {c["purpose"]: c["granted"] for c in consents}["skills"] is True
    assert len(rows(account_db, CandidateProfile)) == 1


def test_if_persisting_the_event_fails_the_whole_transaction_is_rolled_back(
    account_client: TestClient, account_db: Factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A real failure at commit time (a constraint), not just an exception before it."""
    headers = sign_in(account_client, ANA)
    original = AuditRecorder.record

    def invalid_event(
        self: AuditRecorder,
        details: AuditDetails,
        *,
        actor: AuditActor | None = None,
        resource_id: int | None = None,
        outcome: AuditOutcome = AuditOutcome.SUCCESS,
    ) -> AuditEvent:
        event = original(self, details, actor=actor, resource_id=resource_id, outcome=outcome)
        event.action = "profile.exported"  # outside the closed vocabulary: the CHECK rejects it
        return event

    monkeypatch.setattr(AuditRecorder, "record", invalid_event)

    response = account_client.post(PROFILE, json={"display_name": "Ana Dev"}, headers=headers)
    monkeypatch.undo()

    assert response.status_code == 500
    assert rows(account_db, CandidateProfile) == []
    assert events(account_db, AuditAction.PROFILE_CREATED) == []
    assert account_client.get(PROFILE, headers=headers).status_code == 404


def test_a_committed_operation_always_has_its_event(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)

    assert len(rows(account_db, CandidateProfile)) == 1
    assert len(events(account_db, AuditAction.PROFILE_CREATED)) == 1


# --------------------------------------------------------------------------- reading the trail
def test_only_an_administrator_can_read_the_audit_trail(
    account_client: TestClient, user_store: UserStore
) -> None:
    ana = sign_in(account_client, ANA)
    company = sign_in(account_client, HR, "empresa")
    admin = sign_in_admin(account_client, user_store, ADMIN)

    assert account_client.get(AUDIT_EVENTS).status_code == 401
    assert account_client.get(AUDIT_EVENTS, headers=ana).status_code == 403
    assert account_client.get(AUDIT_EVENTS, headers=company).status_code == 403
    assert account_client.get(AUDIT_EVENTS, headers=admin).status_code == 200


def test_the_trail_exposes_pseudonyms_and_never_identities(
    account_client: TestClient, user_store: UserStore
) -> None:
    ana = sign_in(account_client, ANA)
    create_profile(account_client, ana)
    admin = sign_in_admin(account_client, user_store, ADMIN)

    page = account_client.get(AUDIT_EVENTS, headers=admin)

    assert page.status_code == 200, page.text
    text = page.text
    assert ANA not in text
    assert ADMIN not in text
    assert "Ana Dev" not in text
    for item in page.json()["items"]:
        assert set(item) == {
            "event_id",
            "occurred_at",
            "action",
            "outcome",
            "actor_ref",
            "actor_role",
            "resource_type",
            "resource_ref",
            "request_id",
            "schema_version",
            "details",
        }


def test_reading_the_trail_is_itself_audited(
    account_client: TestClient, account_db: Factory, user_store: UserStore
) -> None:
    admin = sign_in_admin(account_client, user_store, ADMIN)

    account_client.get(AUDIT_EVENTS, headers=admin)

    [event] = events(account_db, AuditAction.AUDIT_READ)
    assert (event.actor_role, event.outcome) == ("admin", "success")
    assert event.details["result_count"] >= 1


def test_the_trail_can_be_filtered_and_paged_newest_first(
    account_client: TestClient, user_store: UserStore
) -> None:
    ana = sign_in(account_client, ANA)
    create_profile(account_client, ana)
    admin = sign_in_admin(account_client, user_store, ADMIN)

    only_created = account_client.get(
        AUDIT_EVENTS, params={"action": "profile.created"}, headers=admin
    ).json()
    first = account_client.get(AUDIT_EVENTS, params={"limit": 2}, headers=admin).json()
    second = account_client.get(
        AUDIT_EVENTS, params={"limit": 2, "before": first["next_cursor"]}, headers=admin
    ).json()

    assert [item["action"] for item in only_created["items"]] == ["profile.created"]
    assert len(first["items"]) == 2
    assert first["next_cursor"] is not None
    first_ids = {item["event_id"] for item in first["items"]}
    assert first_ids.isdisjoint(item["event_id"] for item in second["items"])


def test_filters_only_accept_the_closed_vocabulary(
    account_client: TestClient, user_store: UserStore
) -> None:
    admin = sign_in_admin(account_client, user_store, ADMIN)

    for params in ({"action": "profile.exported"}, {"outcome": "maybe"}, {"limit": 1000}):
        assert account_client.get(AUDIT_EVENTS, params=params, headers=admin).status_code == 422


@pytest.mark.parametrize("method", ["put", "patch", "delete", "post"])
def test_the_audit_trail_has_no_write_endpoints(
    account_client: TestClient, user_store: UserStore, method: str
) -> None:
    admin = sign_in_admin(account_client, user_store, ADMIN)

    response = account_client.request(method, AUDIT_EVENTS, headers=admin)

    assert response.status_code == 405
