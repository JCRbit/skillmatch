"""The recorder stages events on the caller's session; the pseudonymizer hides identifiers."""

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from typing import cast

import pytest
from pydantic import SecretStr
from sqlalchemy import Table, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from skillmatch.core.config import Environment, Settings
from skillmatch.core.logging import request_id_var
from skillmatch.modules.audit import (
    AUDIT_KEY_MIN_LENGTH,
    AuditActor,
    AuditActorRole,
    AuditConfigurationError,
    AuditEvent,
    AuditOutcome,
    AuditRead,
    AuditRecorder,
    AuditResourceType,
    AuthLoginFailed,
    LoginFailure,
    ProfileCreated,
    Pseudonymizer,
)

KEY = b"unit-test-audit-key-0123456789abcdef"
AUTH_SECRET = SecretStr("unit-test-auth-secret-0123456789abcdef")


def _run[T](scenario: Callable[[AsyncSession], Awaitable[T]]) -> T:
    """Run ``scenario`` against an empty in-memory database holding only the audit table."""

    async def _main() -> T:
        engine = create_async_engine(
            "sqlite+aiosqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        try:
            async with engine.begin() as connection:
                await connection.run_sync(cast(Table, AuditEvent.__table__).create)
            async with async_sessionmaker(engine, expire_on_commit=False)() as session:
                return await scenario(session)
        finally:
            await engine.dispose()

    return asyncio.run(_main())


async def _count(session: AsyncSession) -> int:
    return (await session.execute(select(func.count()).select_from(AuditEvent))).scalar_one()


# --------------------------------------------------------------------------- pseudonymizer
def test_a_reference_is_a_stable_64_digit_hex_string() -> None:
    pseudonymizer = Pseudonymizer(KEY)

    reference = pseudonymizer.ref("user", 7)

    assert reference == pseudonymizer.ref("user", 7)
    assert len(reference) == 64
    int(reference, 16)


def test_a_reference_depends_on_the_key_the_kind_and_the_identifier() -> None:
    pseudonymizer = Pseudonymizer(KEY)

    reference = pseudonymizer.ref("user", 7)

    assert reference != pseudonymizer.ref("user", 8)
    assert reference != pseudonymizer.ref("project", 7)
    assert reference != Pseudonymizer(b"another-audit-key-0123456789abcdef").ref("user", 7)


def test_a_reference_does_not_contain_the_identifier_it_hides() -> None:
    assert "424242" not in Pseudonymizer(KEY).ref("user", 424242)


def test_an_empty_key_is_a_configuration_error() -> None:
    with pytest.raises(AuditConfigurationError):
        Pseudonymizer(b"")


@pytest.mark.parametrize("environment", [Environment.STAGING, Environment.PRODUCTION])
def test_staging_and_production_refuse_a_missing_or_short_key(environment: Environment) -> None:
    for key in ("", "too-short"):
        settings = Settings(
            environment=environment,
            auth_service_secret=AUTH_SECRET,
            audit_pseudonym_key=SecretStr(key),
        )
        with pytest.raises(AuditConfigurationError):
            Pseudonymizer.from_settings(settings)


@pytest.mark.parametrize("environment", [Environment.STAGING, Environment.PRODUCTION])
def test_staging_and_production_accept_a_long_key(environment: Environment) -> None:
    settings = Settings(
        environment=environment,
        auth_service_secret=AUTH_SECRET,
        audit_pseudonym_key=SecretStr("k" * AUDIT_KEY_MIN_LENGTH),
    )

    assert len(Pseudonymizer.from_settings(settings).ref("user", 1)) == 64


def test_local_runs_fall_back_to_a_development_key_that_differs_from_a_real_one() -> None:
    local = Pseudonymizer.from_settings(Settings(environment=Environment.TEST))
    configured = Pseudonymizer.from_settings(
        Settings(environment=Environment.TEST, audit_pseudonym_key=SecretStr("k" * 40))
    )

    assert local.ref("user", 1) != configured.ref("user", 1)


# --------------------------------------------------------------------------- recorder
def test_recording_stages_an_event_without_committing_or_flushing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def scenario(session: AsyncSession) -> None:
        async def boom() -> None:
            raise AssertionError("the recorder must never commit or flush")

        monkeypatch.setattr(session, "commit", boom)
        monkeypatch.setattr(session, "flush", boom)

        event = AuditRecorder(session, pseudonymizer=Pseudonymizer(KEY)).record(ProfileCreated())

        assert event in session.new

    _run(scenario)


def test_a_staged_event_is_persisted_by_the_callers_commit() -> None:
    async def scenario(session: AsyncSession) -> int:
        AuditRecorder(session, pseudonymizer=Pseudonymizer(KEY)).record(ProfileCreated())
        await session.commit()
        return await _count(session)

    assert _run(scenario) == 1


def test_a_rolled_back_transaction_leaves_no_event() -> None:
    async def scenario(session: AsyncSession) -> int:
        AuditRecorder(session, pseudonymizer=Pseudonymizer(KEY)).record(ProfileCreated())
        await session.rollback()
        return await _count(session)

    assert _run(scenario) == 0


def test_the_event_carries_pseudonyms_role_action_and_validated_details() -> None:
    pseudonymizer = Pseudonymizer(KEY)

    async def scenario(session: AsyncSession) -> AuditEvent:
        recorder = AuditRecorder(session, pseudonymizer=pseudonymizer)
        return recorder.record(
            ProfileCreated(),
            actor=AuditActor(user_id=11, role=AuditActorRole.TALENTO),
            resource_id=22,
        )

    event = _run(scenario)

    assert event.action == "profile.created"
    assert event.outcome == AuditOutcome.SUCCESS.value
    assert event.actor_ref == pseudonymizer.ref("user", 11)
    assert event.actor_role == "talento"
    assert event.resource_type == AuditResourceType.CANDIDATE_PROFILE.value
    assert event.resource_ref == pseudonymizer.ref("candidate_profile", 22)
    assert event.details == {}
    assert "11" not in (event.actor_ref or "")


def test_an_event_without_actor_or_resource_has_no_references() -> None:
    async def scenario(session: AsyncSession) -> AuditEvent:
        return AuditRecorder(session, pseudonymizer=Pseudonymizer(KEY)).record(
            AuditRead(result_count=0)
        )

    event = _run(scenario)

    assert event.actor_ref is None
    assert event.actor_role is None
    assert event.resource_ref is None


def test_an_outcome_the_details_do_not_accept_is_a_programming_error() -> None:
    async def scenario(session: AsyncSession) -> None:
        recorder = AuditRecorder(session, pseudonymizer=Pseudonymizer(KEY))
        with pytest.raises(ValueError, match="outcome"):
            recorder.record(ProfileCreated(), outcome=AuditOutcome.DENIED)
        with pytest.raises(ValueError, match="outcome"):
            recorder.record(AuthLoginFailed(reason=LoginFailure.INVALID_CREDENTIALS))

    _run(scenario)


def test_only_a_uuid_request_id_is_stored_and_in_canonical_form() -> None:
    async def scenario(session: AsyncSession) -> list[str | None]:
        recorder = AuditRecorder(session, pseudonymizer=Pseudonymizer(KEY))
        seen: list[str | None] = []
        value = uuid.uuid4()
        for raw in (value.hex, str(value), "ana.garcia@example.com", "not-a-uuid", None):
            token = request_id_var.set(raw)
            try:
                seen.append(recorder.record(ProfileCreated()).request_id)
            finally:
                request_id_var.reset(token)
        assert seen[:2] == [value.hex, value.hex]
        return seen

    assert _run(scenario)[2:] == [None, None, None]


def test_building_the_recorder_never_needs_the_audit_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """A deployment without a key still serves requests that do not record anything."""
    monkeypatch.setenv("SKILLMATCH_ENVIRONMENT", "production")

    async def scenario(session: AsyncSession) -> None:
        AuditRecorder(session)

    _run(scenario)
