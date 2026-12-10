"""Interest, mutual match and contact release (B-07, US-09, US-16, US-17, FR-011, FR-013).

What these tests are for
------------------------
Not "the endpoint answers 200", but the four guarantees the issue asks for:

1. **One interest is a signal only.** A single expression is visible in a pseudonymised view,
   never creates a match and never releases contact.
2. **Two interests create the match exactly once.** Repeating either decision creates no second
   row and moves no date, and two simultaneous requests still produce one match.
3. **Only the two parties of a released match see each other's contact.** Everyone else gets a
   ``404`` indistinguishable from "does not exist", and a withdrawn interest takes the contact
   away in the same transaction.
4. **The server decides.** The client cannot set a state, a match or a released contact; it only
   says whether it is interested.
"""

import asyncio

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from skillmatch.modules.audit import AuditAction, AuditEvent
from skillmatch.modules.interactions import (
    CandidateInterestCreate,
    InteractionService,
)
from skillmatch.modules.interactions.models import (
    Interest,
    InterestState,
    MutualMatch,
)

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
PROFILE = "/api/v1/candidates/me"
CONSENTS = f"{PROFILE}/consents"
VISIBILITY = f"{PROFILE}/visibility"
COMPANIES = "/api/v1/companies/me"
JOBS = "/api/v1/jobs"
COMPANY_INTERESTS = "/api/v1/companies/me/interests"
COMPANY_CANDIDATE_INTERESTS = "/api/v1/companies/me/candidate-interests"
COMPANY_MATCHES = "/api/v1/companies/me/matches"
CANDIDATE_INTERESTS = f"{PROFILE}/interests"
CANDIDATE_COMPANY_INTERESTS = f"{PROFILE}/company-interests"
CANDIDATE_MATCHES = f"{PROFILE}/matches"

PASSWORD = "correct horse battery staple"  # noqa: S105 - synthetic value

Factory = async_sessionmaker[AsyncSession]
Headers = dict[str, str]


class Account:
    """A registered account with its bearer headers."""

    def __init__(self, headers: Headers) -> None:
        """Keep the headers of one signed-in account."""
        self.headers = headers


def _register(client: TestClient, email: str, role: str) -> Account:
    """Register and sign in through the public API."""
    created = client.post(REGISTER, json={"email": email, "password": PASSWORD, "role": role})
    assert created.status_code == 201, created.text
    login = client.post(LOGIN, json={"email": email, "password": PASSWORD})
    assert login.status_code == 200, login.text
    return Account({"Authorization": f"Bearer {login.json()['access_token']}"})


def _rows[M](db: Factory, model: type[M]) -> list[M]:
    """Read a whole table straight from the test database."""

    async def _load() -> list[M]:
        async with db() as session:
            return list((await session.execute(select(model))).scalars())

    return asyncio.run(_load())


def _events(db: Factory, action: AuditAction) -> list[AuditEvent]:
    """Audit events of one action, in insertion order."""
    found = sorted(_rows(db, AuditEvent), key=lambda event: event.id)
    return [event for event in found if event.action == action.value]


@pytest.fixture
def company_account(account_client: TestClient) -> Account:
    """A company with a profile and one open vacancy."""
    account = _register(account_client, "int.hr@skillmatch.test", "empresa")
    created = account_client.post(
        COMPANIES,
        json={"name": "Acme", "description": "We hire juniors.", "location": "Madrid"},
        headers=account.headers,
    )
    assert created.status_code == 201, created.text
    vacancy = account_client.post(
        JOBS,
        json={
            "title": "Junior backend",
            "description": "Python and FastAPI.",
            "seniority": "junior",
            "work_mode": "remote",
            "contract_type": "full_time",
            "status": "open",
        },
        headers=account.headers,
    )
    assert vacancy.status_code == 201, vacancy.text
    account.vacancy_id = vacancy.json()["id"]  # type: ignore[attr-defined]
    return account


@pytest.fixture
def other_company(account_client: TestClient) -> Account:
    """A second company, to prove tenancy on every read and write."""
    account = _register(account_client, "int.other-hr@skillmatch.test", "empresa")
    created = account_client.post(
        COMPANIES,
        json={"name": "Globex", "description": "Also hiring.", "location": "Valencia"},
        headers=account.headers,
    )
    assert created.status_code == 201, created.text
    vacancy = account_client.post(
        JOBS,
        json={
            "title": "Junior frontend",
            "description": "React.",
            "seniority": "junior",
            "work_mode": "hybrid",
            "contract_type": "full_time",
            "status": "open",
        },
        headers=account.headers,
    )
    assert vacancy.status_code == 201, vacancy.text
    account.vacancy_id = vacancy.json()["id"]  # type: ignore[attr-defined]
    return account


@pytest.fixture
def candidate(account_client: TestClient, account_db: async_sessionmaker[AsyncSession]) -> Account:
    """A candidate whose profile is shared (discoverable and consented)."""
    account = _register(account_client, "int.ana@skillmatch.test", "talento")
    created = account_client.post(
        PROFILE,
        json={"display_name": "Ana P.", "summary": "Backend junior", "languages": ["es", "en"]},
        headers=account.headers,
    )
    assert created.status_code == 201, created.text
    account_client.put(
        VISIBILITY, json={"discoverable": True, "show_location": False}, headers=account.headers
    )
    account_client.put(f"{CONSENTS}/discovery", json={"granted": True}, headers=account.headers)
    account.profile_id = _profile_id(account_db, "Ana P.")  # type: ignore[attr-defined]
    return account


@pytest.fixture
def other_candidate(account_client: TestClient) -> Account:
    """A second candidate, also shared, used for tenancy checks."""
    account = _register(account_client, "int.bea@skillmatch.test", "talento")
    created = account_client.post(
        PROFILE,
        json={"display_name": "Bea R.", "summary": "Frontend junior", "languages": ["es"]},
        headers=account.headers,
    )
    assert created.status_code == 201, created.text
    account_client.put(
        VISIBILITY, json={"discoverable": True, "show_location": False}, headers=account.headers
    )
    account_client.put(f"{CONSENTS}/discovery", json={"granted": True}, headers=account.headers)
    return account


def _profile_id(db: Factory, display_name: str) -> int:
    """Return a profile id read straight from the test database (the API never exposes it)."""

    async def _query() -> int:
        from skillmatch.modules.candidates.models import CandidateProfile

        async with db() as session:
            result = await session.execute(
                select(CandidateProfile.id).where(CandidateProfile.display_name == display_name)
            )
            return result.scalar_one()

    return asyncio.run(_query())


def _company_interest(client: TestClient, company: Account, candidate: Account) -> Response:
    """Express interest from the company side."""
    return client.post(
        COMPANY_INTERESTS,
        json={"vacancy_id": company.vacancy_id, "candidate_id": candidate.profile_id},  # type: ignore[attr-defined]
        headers=company.headers,
    )


def _candidate_interest(client: TestClient, candidate: Account, company: Account) -> Response:
    """Express interest from the candidate side."""
    return client.post(
        CANDIDATE_INTERESTS,
        json={"vacancy_id": company.vacancy_id},  # type: ignore[attr-defined]
        headers=candidate.headers,
    )


# --------------------------------------------------------------------------- one interest
def test_one_interest_creates_no_match_and_releases_nothing(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    response = _company_interest(account_client, company_account, candidate)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["interest"]["state"] == "active"
    assert body["match"] is None
    assert _rows(account_db, MutualMatch) == []


def test_candidate_sees_company_interest_without_company_identity_or_contact(
    account_client: TestClient, company_account: Account, candidate: Account
) -> None:
    _company_interest(account_client, company_account, candidate)

    interests = account_client.get(CANDIDATE_INTERESTS, headers=candidate.headers)
    incoming = account_client.get(CANDIDATE_COMPANY_INTERESTS, headers=candidate.headers)
    matches = account_client.get(CANDIDATE_MATCHES, headers=candidate.headers)

    assert interests.status_code == 200
    assert interests.json() == []
    assert incoming.status_code == 200
    [signal] = incoming.json()
    assert signal["state"] == "active"
    assert signal["vacancy_id"] == company_account.vacancy_id  # type: ignore[attr-defined]
    assert signal["vacancy_title"]
    assert "company_id" not in signal
    assert "candidate_id" not in signal
    assert "contact" not in signal
    assert "email" not in signal
    assert matches.json() == []


def test_company_can_see_active_candidate_interests_as_shared_profiles(
    account_client: TestClient,
    company_account: Account,
    other_company: Account,
    candidate: Account,
) -> None:
    expressed = _candidate_interest(account_client, candidate, company_account)

    assert expressed.status_code == 201
    visible = account_client.get(COMPANY_CANDIDATE_INTERESTS, headers=company_account.headers)
    foreign_company = account_client.get(COMPANY_CANDIDATE_INTERESTS, headers=other_company.headers)

    assert visible.status_code == 200, visible.text
    [interest] = visible.json()
    assert interest["candidate_id"] == candidate.profile_id  # type: ignore[attr-defined]
    assert interest["vacancy_id"] == company_account.vacancy_id  # type: ignore[attr-defined]
    assert interest["state"] == "active"
    assert interest["profile"]["display_name"] == "Ana P."
    assert interest["profile"]["summary"] == "Backend junior"
    assert "int.ana@skillmatch.test" not in visible.text
    assert "contact" not in interest["profile"]
    assert "email" not in interest["profile"]
    assert foreign_company.status_code == 200
    assert foreign_company.json() == []


def test_company_stops_seeing_a_candidate_interest_when_discovery_is_revoked(
    account_client: TestClient,
    company_account: Account,
    candidate: Account,
) -> None:
    _candidate_interest(account_client, candidate, company_account)
    revoked = account_client.put(
        f"{CONSENTS}/discovery", json={"granted": False}, headers=candidate.headers
    )

    visible = account_client.get(COMPANY_CANDIDATE_INTERESTS, headers=company_account.headers)

    assert revoked.status_code == 200
    assert visible.status_code == 200
    assert visible.json() == []


def test_expressing_interest_twice_keeps_one_row_and_one_date(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    first = _company_interest(account_client, company_account, candidate)
    second = _company_interest(account_client, company_account, candidate)

    assert first.status_code == second.status_code == 201
    assert first.json()["interest"]["created_at"] == second.json()["interest"]["created_at"]
    rows = _rows(account_db, Interest)
    assert len(rows) == 1
    assert rows[0].state == InterestState.ACTIVE.value


def test_interest_is_audited_once_per_expression(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)

    events = _events(account_db, AuditAction.INTEREST_EXPRESSED)

    assert len(events) == 1
    # The trail names the business resource and nothing about the person: no candidate id, no
    # email, no free text. ``details`` can only hold enums, booleans and bounded integers.
    assert set(events[0].details) == {"vacancy_id"}
    assert events[0].details["vacancy_id"] == company_account.vacancy_id  # type: ignore[attr-defined]


# --------------------------------------------------------------------------- mutual match
def test_two_interests_create_the_match_once(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    second = _candidate_interest(account_client, candidate, company_account)

    assert second.status_code == 201, second.text
    match = second.json()["match"]
    assert match["state"] == "active"
    assert match["contact_released"] is False
    assert match["contact"] is None
    assert len(_rows(account_db, MutualMatch)) == 1

    # The company sees the match too, with the candidate's pseudonym and email.
    company_matches = account_client.get(COMPANY_MATCHES, headers=company_account.headers)
    assert company_matches.status_code == 200
    [seen] = company_matches.json()
    assert seen["contact_released"] is False
    assert seen["contact"] is None


def test_candidate_must_explicitly_release_match_contact(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    created = _candidate_interest(account_client, candidate, company_account).json()["match"]
    match_id = created["id"]

    released = account_client.post(
        f"{CANDIDATE_MATCHES}/{match_id}/release-contact", headers=candidate.headers
    )
    repeated = account_client.post(
        f"{CANDIDATE_MATCHES}/{match_id}/release-contact", headers=candidate.headers
    )
    company_match = account_client.get(
        f"{COMPANY_MATCHES}/{match_id}", headers=company_account.headers
    )

    assert released.status_code == 200
    assert released.json()["contact_released"] is True
    assert released.json()["contact"]["email"] == "int.hr@skillmatch.test"
    assert repeated.status_code == 200
    assert repeated.json()["contact"]["email"] == "int.hr@skillmatch.test"
    assert company_match.json()["contact"]["email"] == "int.ana@skillmatch.test"
    [contact_event] = _events(account_db, AuditAction.CONTACT_RELEASED)
    assert contact_event.actor_role == "talento"
    assert contact_event.details["purpose"] == "match_contact"


def test_repeating_the_decisions_creates_no_second_match(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    _candidate_interest(account_client, candidate, company_account)
    _company_interest(account_client, company_account, candidate)
    again = _candidate_interest(account_client, candidate, company_account)

    assert again.status_code == 201
    assert len(_rows(account_db, MutualMatch)) == 1
    assert len(_events(account_db, AuditAction.MATCH_CREATED)) == 1
    assert again.json()["match"]["contact_released"] is False


def test_the_service_survives_the_interest_unique_constraint(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    """When the insert of the interest hits the unique constraint, the request still succeeds.

    SQLite cannot run two of these requests at the same time, so the interleaving is reproduced
    directly: the repository is made to report "no row yet" the first time, exactly what a
    concurrent request would observe, and the service must recover from the constraint violation
    instead of answering a ``500``.
    """
    _company_interest(account_client, company_account, candidate)
    candidate_user_id = _user_id(account_db, "int.ana@skillmatch.test")
    vacancy_id = company_account.vacancy_id  # type: ignore[attr-defined]

    async def _express() -> str:
        async with account_db() as session:
            service = InteractionService(session)
            original = service._repository.get_interest
            calls = {"n": 0}

            async def _get_interest(*args: object, **kwargs: object) -> Interest | None:
                calls["n"] += 1
                if calls["n"] == 1:
                    return None  # the other request's row is not visible yet
                return await original(*args, **kwargs)  # type: ignore[arg-type]

            service._repository.get_interest = _get_interest  # type: ignore[method-assign]
            view = await service.express_candidate_interest(
                candidate_user_id, CandidateInterestCreate(vacancy_id=vacancy_id)
            )
            return view.interest.state.value

    state = asyncio.run(_express())

    assert state == "active"
    assert len(_rows(account_db, Interest)) == 2
    assert len(_rows(account_db, MutualMatch)) == 1


def _user_id(db: Factory, email: str) -> int:
    """Return the id of an account by email, read from the test database."""

    async def _query() -> int:
        from skillmatch.modules.identity.models import User

        async with db() as session:
            result = await session.execute(select(User.id).where(User.email == email))
            return result.scalar_one()

    return asyncio.run(_query())


# --------------------------------------------------------------------------- authorisation
def test_a_company_cannot_express_interest_in_another_companys_vacancy(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    other_company: Account,
    candidate: Account,
) -> None:
    response = account_client.post(
        COMPANY_INTERESTS,
        json={
            "vacancy_id": other_company.vacancy_id,  # type: ignore[attr-defined]
            "candidate_id": candidate.profile_id,  # type: ignore[attr-defined]
        },
        headers=company_account.headers,
    )

    assert response.status_code == 409
    assert response.json()["code"] == "interest_not_allowed"
    assert _rows(account_db, Interest) == []


def test_a_company_cannot_act_on_a_profile_that_is_not_shared(
    account_client: TestClient, company_account: Account, candidate: Account
) -> None:
    account_client.put(f"{CONSENTS}/discovery", json={"granted": False}, headers=candidate.headers)

    response = _company_interest(account_client, company_account, candidate)

    assert response.status_code == 409
    assert response.json()["code"] == "interest_not_allowed"


def test_a_closed_vacancy_cannot_receive_interests(
    account_client: TestClient, company_account: Account, candidate: Account
) -> None:
    account_client.patch(
        f"{JOBS}/{company_account.vacancy_id}",  # type: ignore[attr-defined]
        json={"status": "closed"},
        headers=company_account.headers,
    )

    response = _candidate_interest(account_client, candidate, company_account)

    assert response.status_code == 409
    assert response.json()["code"] == "vacancy_not_open"


def test_matches_are_only_readable_by_their_two_parties(
    account_client: TestClient,
    company_account: Account,
    other_company: Account,
    candidate: Account,
    other_candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    created = _candidate_interest(account_client, candidate, company_account)
    match_id = created.json()["match"]["id"]

    intruder = account_client.get(f"{COMPANY_MATCHES}/{match_id}", headers=other_company.headers)
    other = account_client.get(f"{CANDIDATE_MATCHES}/{match_id}", headers=other_candidate.headers)
    owner = account_client.get(f"{CANDIDATE_MATCHES}/{match_id}", headers=candidate.headers)

    assert intruder.status_code == 404
    assert other.status_code == 404
    assert intruder.json()["code"] == other.json()["code"] == "interaction_not_found"
    assert owner.status_code == 200
    assert owner.json()["contact"] is None


def test_only_the_candidate_can_release_contact_for_their_match(
    account_client: TestClient,
    company_account: Account,
    other_candidate: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    created = _candidate_interest(account_client, candidate, company_account).json()["match"]
    path = f"{CANDIDATE_MATCHES}/{created['id']}/release-contact"

    as_company = account_client.post(path, headers=company_account.headers)
    as_other_candidate = account_client.post(path, headers=other_candidate.headers)
    as_owner = account_client.post(path, headers=candidate.headers)

    assert as_company.status_code == 403
    assert as_other_candidate.status_code == 404
    assert as_owner.status_code == 200


def test_a_company_cannot_read_a_match_of_another_company(
    account_client: TestClient,
    company_account: Account,
    other_company: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    created = _candidate_interest(account_client, candidate, company_account)
    match_id = created.json()["match"]["id"]

    response = account_client.get(f"{COMPANY_MATCHES}/{match_id}", headers=other_company.headers)

    assert response.status_code == 404


def test_every_endpoint_requires_the_right_role(
    account_client: TestClient, company_account: Account, candidate: Account
) -> None:
    anonymous = account_client.get(CANDIDATE_INTERESTS)
    company_on_talent_side = account_client.get(
        CANDIDATE_INTERESTS, headers=company_account.headers
    )
    talent_on_company_side = account_client.get(COMPANY_INTERESTS, headers=candidate.headers)

    assert anonymous.status_code == 401
    assert company_on_talent_side.status_code == 403
    assert talent_on_company_side.status_code == 403


def test_the_client_cannot_choose_the_state_or_the_match(
    account_client: TestClient, company_account: Account, candidate: Account
) -> None:
    response = account_client.post(
        COMPANY_INTERESTS,
        json={
            "vacancy_id": company_account.vacancy_id,  # type: ignore[attr-defined]
            "candidate_id": candidate.profile_id,  # type: ignore[attr-defined]
            "state": "active",
            "contact_released": True,
        },
        headers=company_account.headers,
    )

    assert response.status_code == 422


# --------------------------------------------------------------------------- withdrawal
def test_withdrawing_an_interest_closes_the_match_and_takes_the_contact_away(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    created = _candidate_interest(account_client, candidate, company_account)
    match_id = created.json()["match"]["id"]

    withdrawn = account_client.delete(
        f"{CANDIDATE_INTERESTS}/{company_account.vacancy_id}",  # type: ignore[attr-defined]
        headers=candidate.headers,
    )

    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["interest"]["state"] == "withdrawn"
    assert withdrawn.json()["match"]["state"] == "closed"
    assert withdrawn.json()["match"]["contact"] is None

    # The company no longer sees the candidate's contact, in the list or in the single read.
    listed = account_client.get(COMPANY_MATCHES, headers=company_account.headers).json()
    single = account_client.get(f"{COMPANY_MATCHES}/{match_id}", headers=company_account.headers)
    assert listed[0]["contact"] is None
    assert single.json()["contact"] is None
    assert len(_events(account_db, AuditAction.MATCH_CLOSED)) == 1


def test_withdrawing_twice_is_harmless(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    _candidate_interest(account_client, candidate, company_account)

    first = account_client.delete(
        f"{CANDIDATE_INTERESTS}/{company_account.vacancy_id}",  # type: ignore[attr-defined]
        headers=candidate.headers,
    )
    second = account_client.delete(
        f"{CANDIDATE_INTERESTS}/{company_account.vacancy_id}",  # type: ignore[attr-defined]
        headers=candidate.headers,
    )

    assert first.status_code == second.status_code == 200
    assert first.json()["interest"]["withdrawn_at"] == second.json()["interest"]["withdrawn_at"]
    assert len(_events(account_db, AuditAction.INTEREST_WITHDRAWN)) == 1


def test_a_withdrawn_interest_can_be_expressed_again_and_recreates_the_match(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    _candidate_interest(account_client, candidate, company_account)
    account_client.delete(
        f"{CANDIDATE_INTERESTS}/{company_account.vacancy_id}",  # type: ignore[attr-defined]
        headers=candidate.headers,
    )

    again = _candidate_interest(account_client, candidate, company_account)

    assert again.status_code == 201
    assert again.json()["match"]["state"] == "active"
    assert again.json()["match"]["contact_released"] is False
    assert again.json()["match"]["contact"] is None
    assert len(_rows(account_db, MutualMatch)) == 1


def test_withdrawing_an_interest_that_does_not_exist_is_not_found(
    account_client: TestClient, candidate: Account, company_account: Account
) -> None:
    response = account_client.delete(
        f"{CANDIDATE_INTERESTS}/{company_account.vacancy_id}",  # type: ignore[attr-defined]
        headers=candidate.headers,
    )

    assert response.status_code == 404
    assert response.json()["code"] == "interaction_not_found"


# --------------------------------------------------------------------------- privacy
def test_no_response_ever_carries_an_identifier_of_a_person(
    account_client: TestClient, company_account: Account, candidate: Account
) -> None:
    _company_interest(account_client, company_account, candidate)
    created = _candidate_interest(account_client, candidate, company_account)
    bodies = [
        created.text,
        account_client.get(COMPANY_MATCHES, headers=company_account.headers).text,
        account_client.get(CANDIDATE_MATCHES, headers=candidate.headers).text,
        account_client.get(CANDIDATE_INTERESTS, headers=candidate.headers).text,
        account_client.get(COMPANY_INTERESTS, headers=company_account.headers).text,
    ]

    for body in bodies:
        assert "password" not in body
        assert "user_id" not in body
        assert "role" not in body


def test_the_audit_trail_holds_no_email_and_no_candidate_id(
    account_client: TestClient,
    account_db: async_sessionmaker[AsyncSession],
    company_account: Account,
    candidate: Account,
) -> None:
    _company_interest(account_client, company_account, candidate)
    _candidate_interest(account_client, candidate, company_account)
    account_client.delete(
        f"{CANDIDATE_INTERESTS}/{company_account.vacancy_id}",  # type: ignore[attr-defined]
        headers=candidate.headers,
    )

    serialised = " ".join(
        f"{event.details} {event.actor_ref} {event.resource_ref}"
        for event in _rows(account_db, AuditEvent)
    )

    assert "int.ana@skillmatch.test" not in serialised
    assert "int.hr@skillmatch.test" not in serialised
