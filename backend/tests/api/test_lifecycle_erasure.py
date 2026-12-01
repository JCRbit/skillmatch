"""Deletion and consent withdrawal reach every dependent and derived datum (B-08, FR-019).

The scenarios run the whole chain with nothing mocked: the API, the request transaction that
deletes local data and queues the deletion job, and the real processor with the real destination
confirming by inspection. The in-memory SQLite database does not enforce foreign keys, which is
the point: nothing here may depend on ``ON DELETE CASCADE``.
"""

import asyncio

import pytest
from fastapi.testclient import TestClient

from skillmatch.modules.audit import AuditAction
from skillmatch.modules.candidates.models import (
    CandidateConsent,
    CandidateProfile,
    CandidateProject,
    CandidateProjectEvidence,
    CandidateProjectEvidenceAudit,
    CandidateSkill,
)
from skillmatch.modules.lifecycle import (
    DeletionJob,
    DeletionJobTarget,
    JobState,
    LifecycleOutbox,
)
from tests.api.b08_support import (
    CANDIDATES,
    CONSENTS,
    PROFILE,
    PROJECT_BODY,
    PROJECTS,
    SKILLS,
    VISIBILITY,
    Factory,
    create_profile,
    events,
    profile_id,
    rows,
    run_lifecycle,
    serialised_events,
    share_everything,
    sign_in,
)

ANA = "erase.ana@skillmatch.test"
BEA = "erase.bea@skillmatch.test"
HR = "erase.hr@skillmatch.test"

DEPENDENT_MODELS = (
    CandidateSkill,
    CandidateConsent,
    CandidateProject,
    CandidateProjectEvidence,
    CandidateProjectEvidenceAudit,
)

Headers = dict[str, str]


def _full_candidate(client: TestClient, email: str, name: str) -> Headers:
    """A candidate with a skill, every consent, a project, its evidences and a review."""
    headers = sign_in(client, email)
    create_profile(client, headers, name)
    skill = client.post(SKILLS, json={"name": "Python", "level": "intermediate"}, headers=headers)
    assert skill.status_code == 201, skill.text
    share_everything(client, headers)
    project = client.post(PROJECTS, json=PROJECT_BODY, headers=headers)
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]
    evidence = client.get(f"{PROJECTS}/{project_id}/evidences", headers=headers).json()[0]
    reviewed = client.patch(
        f"{PROJECTS}/{project_id}/evidences/{evidence['id']}",
        json={"action": "confirm"},
        headers=headers,
    )
    assert reviewed.status_code == 200, reviewed.text
    return headers


def _counts(db: Factory) -> dict[str, int]:
    return {model.__name__: len(rows(db, model)) for model in DEPENDENT_MODELS}


def _jobs(db: Factory) -> list[DeletionJob]:
    return sorted(rows(db, DeletionJob), key=lambda job: job.id)


# --------------------------------------------------------------------------- profile deletion
def test_deleting_a_profile_removes_every_dependent_row_without_relying_on_cascades(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    assert all(count > 0 for count in _counts(account_db).values())

    assert account_client.delete(PROFILE, headers=headers).status_code == 204

    assert rows(account_db, CandidateProfile) == []
    assert _counts(account_db) == dict.fromkeys(_counts(account_db), 0)


def test_deleting_one_profile_leaves_every_other_candidate_untouched(
    account_client: TestClient, account_db: Factory
) -> None:
    ana = _full_candidate(account_client, ANA, "Ana Dev")
    _full_candidate(account_client, BEA, "Bea Dev")
    before = _counts(account_db)
    bea_id = profile_id(account_db, "Bea Dev")

    account_client.delete(PROFILE, headers=ana)

    after = _counts(account_db)
    assert all(after[name] > 0 for name in after)
    assert all(after[name] < before[name] for name in after)
    assert [profile.id for profile in rows(account_db, CandidateProfile)] == [bea_id]
    assert all(row.candidate_id == bea_id for row in rows(account_db, CandidateProject))


def test_the_deletion_job_is_created_in_the_same_transaction_as_the_deletion(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    candidate_id = profile_id(account_db)

    account_client.delete(PROFILE, headers=headers)

    [job] = _jobs(account_db)
    assert (job.kind, job.scope, job.state) == ("profile_erasure", "all", "pending")
    assert (job.candidate_id, job.attempts) == (candidate_id, 0)


def test_if_the_job_cannot_be_queued_nothing_is_deleted(
    account_client: TestClient, account_db: Factory, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    before = _counts(account_db)

    def broken(*_args: object, **_kwargs: object) -> DeletionJob:
        msg = "outbox unavailable"
        raise RuntimeError(msg)

    monkeypatch.setattr(LifecycleOutbox, "enqueue", broken)
    response = account_client.delete(PROFILE, headers=headers)
    monkeypatch.undo()

    assert response.status_code == 500
    assert len(rows(account_db, CandidateProfile)) == 1
    assert _counts(account_db) == before
    assert _jobs(account_db) == []


def test_nothing_stays_reachable_after_the_profile_is_deleted(
    account_client: TestClient, account_db: Factory
) -> None:
    ana = _full_candidate(account_client, ANA, "Ana Dev")
    company = sign_in(account_client, HR, "empresa")
    candidate_id = profile_id(account_db)
    assert account_client.get(f"{CANDIDATES}/{candidate_id}", headers=company).status_code == 200

    account_client.delete(PROFILE, headers=ana)

    assert account_client.get(f"{CANDIDATES}/{candidate_id}", headers=company).status_code == 404
    for url in (PROFILE, SKILLS, CONSENTS, PROJECTS):
        assert account_client.get(url, headers=ana).status_code == 404, url

    visibility_response = account_client.put(
        VISIBILITY,
        json={"discoverable": True, "show_location": True},
        headers=ana,
    )
    assert visibility_response.status_code == 404


def test_the_job_completes_only_when_the_destination_confirms_by_inspection(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    account_client.delete(PROFILE, headers=headers)

    summary = run_lifecycle(account_db)

    assert (summary.claimed, summary.completed) == (1, 1)
    [job] = _jobs(account_db)
    assert job.state == JobState.COMPLETED.value
    assert job.completed_at is not None
    [target] = rows(account_db, DeletionJobTarget)
    assert (target.target, target.state) == ("candidate_data", "confirmed")


def test_the_audit_trail_keeps_the_deletion_without_personal_data(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    account_client.delete(PROFILE, headers=headers)
    run_lifecycle(account_db)

    assert len(events(account_db, AuditAction.PROFILE_DELETED)) == 1
    assert len(events(account_db, AuditAction.DELETION_COMPLETED)) == 1
    trail = serialised_events(account_db)
    for personal in ("Ana Dev", ANA, "Python", PROJECT_BODY["name"], "Madrid"):
        assert personal not in trail, personal
    job_text = repr([vars(job) for job in _jobs(account_db)])
    assert "Ana Dev" not in job_text
    assert ANA not in job_text


def test_a_row_left_behind_by_an_interrupted_deletion_is_swept_and_verified(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    candidate_id = profile_id(account_db)
    account_client.delete(PROFILE, headers=headers)

    async def leave_residue() -> None:
        async with account_db() as session:
            session.add(
                CandidateConsent(
                    candidate_id=candidate_id,
                    purpose="skills",
                    granted=True,
                    policy_version="2026-11",
                )
            )
            await session.commit()

    asyncio.run(leave_residue())
    assert len(rows(account_db, CandidateConsent)) == 1

    summary = run_lifecycle(account_db)

    assert summary.completed == 1
    assert rows(account_db, CandidateConsent) == []


# --------------------------------------------------------------------------- consent withdrawal
@pytest.mark.parametrize("purpose", ["discovery", "location", "skills"])
def test_withdrawing_a_consent_queues_a_purge_for_that_purpose(
    account_client: TestClient, account_db: Factory, purpose: str
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")

    response = account_client.put(f"{CONSENTS}/{purpose}", json={"granted": False}, headers=headers)

    assert response.status_code == 200, response.text
    [job] = _jobs(account_db)
    assert (job.kind, job.scope, job.state) == ("consent_withdrawal", purpose, "pending")
    assert job.candidate_id == profile_id(account_db)


@pytest.mark.parametrize("purpose", ["discovery", "location", "skills"])
def test_a_withdrawn_consent_is_confirmed_once_the_gate_is_verified_closed(
    account_client: TestClient, account_db: Factory, purpose: str
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    account_client.put(f"{CONSENTS}/{purpose}", json={"granted": False}, headers=headers)

    summary = run_lifecycle(account_db)

    assert (summary.claimed, summary.completed) == (1, 1)
    assert _jobs(account_db)[0].state == JobState.COMPLETED.value


def test_withdrawing_discovery_makes_the_profile_unreachable_at_once(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    company = sign_in(account_client, HR, "empresa")
    candidate_id = profile_id(account_db)

    account_client.put(f"{CONSENTS}/discovery", json={"granted": False}, headers=headers)

    # Immediate invalidation: no job has run yet and the profile is already gone for companies.
    assert _jobs(account_db)[0].state == JobState.PENDING.value
    assert account_client.get(f"{CANDIDATES}/{candidate_id}", headers=company).status_code == 404
    profile_response = account_client.get(PROFILE, headers=headers)
    assert profile_response.status_code == 200
    assert profile_response.json()["visibility"]["discoverable"] is False


def test_withdrawing_skills_or_location_removes_them_from_the_projection_at_once(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    company = sign_in(account_client, HR, "empresa")
    candidate_id = profile_id(account_db)
    url = f"{CANDIDATES}/{candidate_id}"
    assert {"skills", "city"} <= set(account_client.get(url, headers=company).json())

    account_client.put(f"{CONSENTS}/skills", json={"granted": False}, headers=headers)
    account_client.put(f"{CONSENTS}/location", json={"granted": False}, headers=headers)

    body = account_client.get(url, headers=company).json()
    assert "skills" not in body
    assert "city" not in body


def test_withdrawal_keeps_the_candidates_own_data(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    before = _counts(account_db)

    account_client.put(f"{CONSENTS}/skills", json={"granted": False}, headers=headers)
    run_lifecycle(account_db)

    assert _counts(account_db) == before
    assert len(rows(account_db, CandidateProfile)) == 1


def test_granting_or_repeating_a_decision_queues_nothing(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)

    account_client.put(f"{CONSENTS}/skills", json={"granted": True}, headers=headers)
    account_client.put(f"{CONSENTS}/skills", json={"granted": True}, headers=headers)
    account_client.put(f"{CONSENTS}/location", json={"granted": False}, headers=headers)

    assert _jobs(account_db) == []


def test_granting_again_before_the_job_runs_supersedes_the_purge(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    company = sign_in(account_client, HR, "empresa")
    candidate_id = profile_id(account_db)
    account_client.put(f"{CONSENTS}/discovery", json={"granted": False}, headers=headers)
    account_client.put(f"{CONSENTS}/discovery", json={"granted": True}, headers=headers)
    visible = {"discoverable": True, "show_location": True}
    account_client.put(VISIBILITY, json=visible, headers=headers)

    summary = run_lifecycle(account_db)

    assert summary.completed == 1  # superseded: nothing the candidate disallows is left
    assert account_client.get(f"{CANDIDATES}/{candidate_id}", headers=company).status_code == 200


def test_withdrawal_and_re_grant_are_both_audited_in_order(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    for granted in (True, False, True):
        account_client.put(f"{CONSENTS}/skills", json={"granted": granted}, headers=headers)

    actions = [e.action for e in events(account_db) if e.action.startswith("consent.")]

    assert actions == ["consent.granted", "consent.withdrawn", "consent.granted"]


# --------------------------------------------------------------------------- project deletion
def test_deleting_a_project_removes_its_evidences_and_their_history_explicitly(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = _full_candidate(account_client, ANA, "Ana Dev")
    project_id = rows(account_db, CandidateProject)[0].id
    assert rows(account_db, CandidateProjectEvidence)
    assert rows(account_db, CandidateProjectEvidenceAudit)

    assert account_client.delete(f"{PROJECTS}/{project_id}", headers=headers).status_code == 204

    assert rows(account_db, CandidateProject) == []
    assert rows(account_db, CandidateProjectEvidence) == []
    assert rows(account_db, CandidateProjectEvidenceAudit) == []
    assert len(rows(account_db, CandidateProfile)) == 1
