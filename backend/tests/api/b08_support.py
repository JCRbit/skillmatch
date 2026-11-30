"""Shared helpers of the B-08 API tests (audit trail and data lifecycle).

Accounts are created through the public API, like the other API tests. Only what the API
deliberately cannot do (an administrator) goes through :class:`~tests.api.conftest.UserStore`, and
the database is read directly to check what was *persisted*, which is what these guarantees are
about.
"""

import asyncio
import json
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from skillmatch.core.config import get_settings
from skillmatch.core.database import Base
from skillmatch.modules.audit import AuditAction, AuditEvent, Pseudonymizer
from skillmatch.modules.candidates.lifecycle import CandidateResidueAdapter
from skillmatch.modules.candidates.models import CandidateProfile
from skillmatch.modules.identity.models import UserRole
from skillmatch.modules.lifecycle import DeletionProcessor, RunSummary
from tests.api.conftest import FAST_HASHER, UserStore

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
PROFILE = "/api/v1/candidates/me"
SKILLS = f"{PROFILE}/skills"
CONSENTS = f"{PROFILE}/consents"
VISIBILITY = f"{PROFILE}/visibility"
PROJECTS = f"{PROFILE}/projects"
CANDIDATES = "/api/v1/candidates"
COMPANIES = "/api/v1/companies"
JOBS = "/api/v1/jobs"
AUDIT_EVENTS = "/api/v1/admin/audit-events"
LIFECYCLE = "/api/v1/admin/lifecycle"

PASSWORD = "correct horse battery staple"  # noqa: S105 - synthetic fixture value

Headers = dict[str, str]
Factory = async_sessionmaker[AsyncSession]

PROFILE_BODY: dict[str, Any] = {
    "display_name": "Ana Dev",
    "summary": "Junior backend developer.",
    "city": "Madrid",
    "languages": ["es", "en"],
}
PROJECT_BODY: dict[str, Any] = {
    "name": "API de Tareas",
    "description": "Construí una API con Python y FastAPI, usando PostgreSQL y Docker.",
    "role": "Backend Developer",
    "stack": ["Python", "FastAPI", "PostgreSQL"],
    "source_type": "manual",
    "source_url": "https://github.com/example-skillmatch/demo",
    "project_date": "2026-03-01",
}


def sign_in(client: TestClient, email: str, role: str = "talento") -> Headers:
    """Register (once) through the public API and return bearer headers."""
    client.post(REGISTER, json={"email": email, "password": PASSWORD, "role": role})
    login = client.post(LOGIN, json={"email": email, "password": PASSWORD})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def sign_in_admin(client: TestClient, user_store: UserStore, email: str) -> Headers:
    """Create an administrator (the API cannot) and sign in."""
    user_store.add(email=email, role=UserRole.ADMIN, password_hash=FAST_HASHER.hash(PASSWORD))
    login = client.post(LOGIN, json={"email": email, "password": PASSWORD})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def create_profile(client: TestClient, headers: Headers, display_name: str = "Ana Dev") -> None:
    """Create a candidate profile."""
    body = {**PROFILE_BODY, "display_name": display_name}
    response = client.post(PROFILE, json=body, headers=headers)
    assert response.status_code == 201, response.text


def share_everything(client: TestClient, headers: Headers) -> None:
    """Grant every consent and make the profile discoverable with its location."""
    for purpose in ("discovery", "location", "skills"):
        response = client.put(f"{CONSENTS}/{purpose}", json={"granted": True}, headers=headers)
        assert response.status_code == 200, response.text
    visibility = client.put(
        VISIBILITY, json={"discoverable": True, "show_location": True}, headers=headers
    )
    assert visibility.status_code == 200, visibility.text


def rows[M: Base](db: Factory, model: type[M]) -> list[M]:
    """Read every row of a table straight from the test database."""

    async def _load() -> list[M]:
        async with db() as session:
            return list((await session.execute(select(model))).scalars())

    return asyncio.run(_load())


def events(db: Factory, action: AuditAction | None = None) -> list[AuditEvent]:
    """Audit events in insertion order, optionally of one action."""
    found = sorted(rows(db, AuditEvent), key=lambda event: event.id)
    return [event for event in found if action is None or event.action == action.value]


def serialised_events(db: Factory) -> str:
    """Every column of every audit event as one string, to search for leaked values."""
    columns = [column.name for column in AuditEvent.__table__.columns]
    return json.dumps(
        [{name: str(getattr(event, name)) for name in columns} for event in events(db)]
    )


def profile_id(db: Factory, display_name: str = "Ana Dev") -> int:
    """Id of a profile by its pseudonym (the API never exposes it)."""
    for profile in rows(db, CandidateProfile):
        if profile.display_name == display_name:
            return profile.id
    msg = f"No profile named {display_name!r}"
    raise AssertionError(msg)


def reference(kind: str, identifier: int) -> str:
    """The opaque reference the audit trail uses for an identifier, as computed by the server."""
    return Pseudonymizer.from_settings(get_settings()).ref(kind, identifier)


def run_lifecycle(db: Factory) -> RunSummary:
    """One pass of the real deletion processor with the real destination."""
    processor = DeletionProcessor(db, [CandidateResidueAdapter(db)])
    return asyncio.run(processor.run_once())
