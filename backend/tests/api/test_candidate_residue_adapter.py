"""The candidates' destination of derived data, checked directly (B-08, FR-019).

``verify`` must look at the database, never assume: these tests pin down each answer it can give
and the one situation it must not misjudge (an id that belongs to another profile again).
"""

import asyncio

from fastapi.testclient import TestClient

from skillmatch.modules.candidates.lifecycle import CandidateResidueAdapter
from skillmatch.modules.candidates.models import CandidateConsent, CandidateProfile
from skillmatch.modules.lifecycle import (
    DerivedIndexPort,
    JobKind,
    PurgeRequest,
    PurgeScope,
    Verification,
)
from tests.api.b08_support import (
    CONSENTS,
    PROFILE,
    Factory,
    create_profile,
    profile_id,
    rows,
    share_everything,
    sign_in,
)

ANA = "adapter.ana@skillmatch.test"


def _erasure(candidate_id: int) -> PurgeRequest:
    return PurgeRequest(candidate_id, PurgeScope.ALL, JobKind.PROFILE_ERASURE)


def _withdrawal(candidate_id: int, scope: PurgeScope) -> PurgeRequest:
    return PurgeRequest(candidate_id, scope, JobKind.CONSENT_WITHDRAWAL)


def _verify(db: Factory, request: PurgeRequest) -> Verification:
    return asyncio.run(CandidateResidueAdapter(db).verify(request))


def _purge(db: Factory, request: PurgeRequest) -> None:
    asyncio.run(CandidateResidueAdapter(db).purge(request))


def test_the_adapter_satisfies_the_destination_contract_and_has_a_stable_name(
    account_db: Factory,
) -> None:
    adapter: DerivedIndexPort = CandidateResidueAdapter(account_db)

    assert adapter.name == "candidate_data"


def test_an_erased_profile_with_nothing_left_verifies_as_absent(account_db: Factory) -> None:
    assert _verify(account_db, _erasure(12345)) is Verification.ABSENT


def test_leftover_rows_are_reported_as_still_present_until_they_are_purged(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    candidate_id = profile_id(account_db)
    account_client.delete(PROFILE, headers=headers)

    async def leave_residue() -> None:
        async with account_db() as session:
            session.add(
                CandidateConsent(
                    candidate_id=candidate_id,
                    purpose="location",
                    granted=True,
                    policy_version="2026-11",
                )
            )
            await session.commit()

    asyncio.run(leave_residue())

    assert _verify(account_db, _erasure(candidate_id)) is Verification.STILL_PRESENT
    _purge(account_db, _erasure(candidate_id))
    assert _verify(account_db, _erasure(candidate_id)) is Verification.ABSENT
    assert rows(account_db, CandidateConsent) == []


def test_purging_is_idempotent(account_db: Factory) -> None:
    for _ in range(3):
        _purge(account_db, _erasure(777))

    assert _verify(account_db, _erasure(777)) is Verification.ABSENT


def test_purge_never_touches_a_profile_that_exists(
    account_client: TestClient, account_db: Factory
) -> None:
    """An id that is a live profile again (SQLite reuses ids) is not ours to clean."""
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    share_everything(account_client, headers)
    candidate_id = profile_id(account_db)
    consents_before = len(rows(account_db, CandidateConsent))

    _purge(account_db, _erasure(candidate_id))

    assert len(rows(account_db, CandidateConsent)) == consents_before
    assert _verify(account_db, _erasure(candidate_id)) is Verification.SUPERSEDED


def test_a_consent_still_granted_is_superseded_and_a_withdrawn_one_is_absent(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    candidate_id = profile_id(account_db)
    account_client.put(f"{CONSENTS}/skills", json={"granted": True}, headers=headers)

    request = _withdrawal(candidate_id, PurgeScope.SKILLS)

    assert _verify(account_db, request) is Verification.SUPERSEDED

    account_client.put(f"{CONSENTS}/skills", json={"granted": False}, headers=headers)

    assert _verify(account_db, request) is Verification.ABSENT


def test_discovery_is_not_confirmed_while_the_profile_is_still_discoverable(
    account_client: TestClient, account_db: Factory
) -> None:
    headers = sign_in(account_client, ANA)
    create_profile(account_client, headers)
    share_everything(account_client, headers)
    candidate_id = profile_id(account_db)
    # Revoke the consent but (simulating a failed invalidation) keep the flag on.
    account_client.put(f"{CONSENTS}/discovery", json={"granted": False}, headers=headers)

    async def force_flag() -> None:
        async with account_db() as session:
            profile = await session.get(CandidateProfile, candidate_id)
            assert profile is not None
            profile.discoverable = True
            await session.commit()

    asyncio.run(force_flag())

    result = _verify(account_db, _withdrawal(candidate_id, PurgeScope.DISCOVERY))

    assert result is Verification.STILL_PRESENT


def test_a_withdrawal_of_a_profile_that_no_longer_exists_is_absent(account_db: Factory) -> None:
    assert _verify(account_db, _withdrawal(4242, PurgeScope.LOCATION)) is Verification.ABSENT
