"""Monitoring and recovery of the deletion queue through the admin API (B-08)."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from skillmatch.modules.audit import AuditAction
from skillmatch.modules.lifecycle import DeletionJob, JobState
from tests.api.b08_support import (
    LIFECYCLE,
    PROFILE,
    Factory,
    create_profile,
    events,
    rows,
    run_lifecycle,
    sign_in,
    sign_in_admin,
)
from tests.api.conftest import UserStore

ADMIN = "lifecycle.admin@skillmatch.test"
ANA = "lifecycle.ana@skillmatch.test"
HR = "lifecycle.hr@skillmatch.test"

ROUTES = [
    ("get", f"{LIFECYCLE}/summary"),
    ("get", f"{LIFECYCLE}/jobs"),
    ("post", f"{LIFECYCLE}/jobs/{uuid4()}/retry"),
]


def _insert_job(db: Factory, *, state: JobState, locked_until: datetime | None = None) -> UUID:
    async def _insert() -> UUID:
        async with db() as session:
            job = DeletionJob(
                kind="profile_erasure",
                candidate_id=1,
                scope="all",
                state=state.value,
                attempts=5 if state is JobState.DEAD else 1,
                max_attempts=5,
                last_failure="adapter_error",
                locked_until=locked_until,
            )
            session.add(job)
            await session.commit()
            return job.job_id

    return asyncio.run(_insert())


@pytest.mark.parametrize(("method", "url"), ROUTES)
def test_only_an_administrator_can_use_the_lifecycle_routes(
    account_client: TestClient, user_store: UserStore, method: str, url: str
) -> None:
    ana = sign_in(account_client, ANA)
    company = sign_in(account_client, HR, "empresa")
    admin = sign_in_admin(account_client, user_store, ADMIN)

    assert account_client.request(method, url).status_code == 401
    assert account_client.request(method, url, headers=ana).status_code == 403
    assert account_client.request(method, url, headers=company).status_code == 403
    assert account_client.request(method, url, headers=admin).status_code in {200, 404}


def test_the_summary_counts_jobs_by_state_and_reports_stuck_ones(
    account_client: TestClient, account_db: Factory, user_store: UserStore
) -> None:
    admin = sign_in_admin(account_client, user_store, ADMIN)
    _insert_job(account_db, state=JobState.PENDING)
    _insert_job(account_db, state=JobState.DEAD)
    past = datetime.now(UTC) - timedelta(hours=1)
    _insert_job(account_db, state=JobState.PROCESSING, locked_until=past)
    future = datetime.now(UTC) + timedelta(hours=1)
    _insert_job(account_db, state=JobState.PROCESSING, locked_until=future)

    summary = account_client.get(f"{LIFECYCLE}/summary", headers=admin).json()

    assert (summary["pending"], summary["processing"], summary["dead"]) == (1, 2, 1)
    assert summary["completed"] == 0
    assert summary["stuck"] == 1
    assert summary["oldest_pending_at"] is not None


def test_the_job_list_shows_destinations_and_never_the_candidate(
    account_client: TestClient, account_db: Factory, user_store: UserStore
) -> None:
    ana = sign_in(account_client, ANA)
    create_profile(account_client, ana)
    account_client.delete(PROFILE, headers=ana)
    run_lifecycle(account_db)
    admin = sign_in_admin(account_client, user_store, ADMIN)

    page = account_client.get(f"{LIFECYCLE}/jobs", headers=admin).json()

    [job] = page["items"]
    assert job["state"] == "completed"
    assert [(t["target"], t["state"]) for t in job["targets"]] == [("candidate_data", "confirmed")]
    assert "candidate_id" not in job
    assert "candidate_id" not in job["targets"][0]
    assert page["next_cursor"] is None


def test_the_job_list_can_be_filtered_by_state_and_paged(
    account_client: TestClient, account_db: Factory, user_store: UserStore
) -> None:
    admin = sign_in_admin(account_client, user_store, ADMIN)
    for _ in range(3):
        _insert_job(account_db, state=JobState.PENDING)
    _insert_job(account_db, state=JobState.DEAD)

    dead = account_client.get(f"{LIFECYCLE}/jobs", params={"state": "dead"}, headers=admin).json()
    first = account_client.get(f"{LIFECYCLE}/jobs", params={"limit": 2}, headers=admin).json()
    second = account_client.get(
        f"{LIFECYCLE}/jobs", params={"limit": 2, "before": first["next_cursor"]}, headers=admin
    ).json()

    assert [job["state"] for job in dead["items"]] == ["dead"]
    assert len(first["items"]) == 2
    assert len(second["items"]) == 2
    assert {j["job_id"] for j in first["items"]}.isdisjoint(j["job_id"] for j in second["items"])


def test_a_dead_job_can_be_retried_and_the_retry_is_audited(
    account_client: TestClient, account_db: Factory, user_store: UserStore
) -> None:
    admin = sign_in_admin(account_client, user_store, ADMIN)
    job_id = _insert_job(account_db, state=JobState.DEAD)

    response = account_client.post(f"{LIFECYCLE}/jobs/{job_id}/retry", headers=admin)

    assert response.status_code == 200, response.text
    assert (response.json()["state"], response.json()["attempts"]) == ("pending", 0)
    [stored] = rows(account_db, DeletionJob)
    assert stored.state == JobState.PENDING.value
    [event] = events(account_db, AuditAction.DELETION_RETRIED)
    assert (event.actor_role, event.outcome) == ("admin", "success")
    assert event.details == {"kind": "profile_erasure"}


@pytest.mark.parametrize("state", [JobState.PENDING, JobState.PROCESSING, JobState.COMPLETED])
def test_a_job_that_is_not_dead_cannot_be_retried(
    account_client: TestClient, account_db: Factory, user_store: UserStore, state: JobState
) -> None:
    admin = sign_in_admin(account_client, user_store, ADMIN)
    job_id = _insert_job(account_db, state=state)

    response = account_client.post(f"{LIFECYCLE}/jobs/{job_id}/retry", headers=admin)

    assert response.status_code == 409
    assert response.json()["code"] == "deletion_job_not_retryable"
    assert rows(account_db, DeletionJob)[0].state == state.value
    assert events(account_db, AuditAction.DELETION_RETRIED) == []


def test_retrying_an_unknown_job_is_a_not_found(
    account_client: TestClient, user_store: UserStore
) -> None:
    admin = sign_in_admin(account_client, user_store, ADMIN)

    response = account_client.post(f"{LIFECYCLE}/jobs/{uuid4()}/retry", headers=admin)

    assert response.status_code == 404
