"""The audit event model: closed vocabularies, no identity columns and append-only behaviour."""

import asyncio
import re
import uuid
from collections.abc import Awaitable, Callable
from enum import StrEnum
from typing import cast

import pytest
from sqlalchemy import (
    Column,
    Delete,
    Integer,
    MetaData,
    String,
    Table,
    Update,
    delete,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from skillmatch.modules.audit import (
    CURRENT_SCHEMA_VERSION,
    AuditAction,
    AuditActorRole,
    AuditEvent,
    AuditImmutableError,
    AuditOutcome,
    AuditResourceType,
)

_AUDIT_TABLE = cast(Table, AuditEvent.__table__)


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
                await connection.run_sync(_AUDIT_TABLE.create)
            async with async_sessionmaker(engine, expire_on_commit=False)() as session:
                return await scenario(session)
        finally:
            await engine.dispose()

    return asyncio.run(_main())


def _sample() -> AuditEvent:
    """A valid event with only the required fields."""
    return AuditEvent(
        action=AuditAction.AUTH_LOGIN.value,
        outcome=AuditOutcome.SUCCESS.value,
        resource_type=AuditResourceType.USER.value,
    )


# --------------------------------------------------------------------------- #
# Shape
# --------------------------------------------------------------------------- #
def test_table_has_no_foreign_keys_and_no_identity_or_payload_columns() -> None:
    columns = set(_AUDIT_TABLE.columns.keys())

    assert not _AUDIT_TABLE.foreign_keys
    assert columns.isdisjoint(
        {"user_id", "email", "password_hash", "token", "ip_address", "payload", "body", "error"}
    )


def test_actor_and_resource_are_optional_but_the_action_is_not() -> None:
    columns = _AUDIT_TABLE.columns

    assert columns["actor_ref"].nullable is True
    assert columns["actor_role"].nullable is True
    assert columns["resource_ref"].nullable is True
    assert columns["action"].nullable is False
    assert columns["outcome"].nullable is False
    assert columns["resource_type"].nullable is False


@pytest.mark.parametrize(
    "vocabulary", [AuditAction, AuditOutcome, AuditResourceType, AuditActorRole]
)
def test_vocabulary_values_are_lowercase_identifiers(vocabulary: type[StrEnum]) -> None:
    for member in vocabulary:
        assert re.fullmatch(r"[a-z_]+(\.[a-z_]+)?", member.value), member.value


def test_action_names_follow_domain_dot_verb_and_fit_the_column() -> None:
    column_type = _AUDIT_TABLE.columns["action"].type
    assert isinstance(column_type, String)
    limit = column_type.length
    assert limit is not None

    for action in AuditAction:
        assert re.fullmatch(r"[a-z_]+\.[a-z_]+", action.value), action.value
        assert len(action.value) <= limit


# --------------------------------------------------------------------------- #
# Inserting
# --------------------------------------------------------------------------- #
def test_an_event_gets_an_id_a_uuid_a_utc_timestamp_and_defaults() -> None:
    async def scenario(session: AsyncSession) -> AuditEvent:
        row = _sample()
        session.add(row)
        await session.commit()
        return row

    row = _run(scenario)

    assert row.id >= 1
    assert isinstance(row.event_id, uuid.UUID)
    assert row.occurred_at.tzinfo is not None
    assert row.schema_version == CURRENT_SCHEMA_VERSION
    assert row.details == {}
    assert row.actor_ref is None
    assert row.actor_role is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("action", "profile.exported"),
        ("outcome", "maybe"),
        ("resource_type", "spaceship"),
        ("actor_role", "root"),
        ("schema_version", 0),
    ],
)
def test_values_outside_the_vocabulary_are_rejected_by_the_database(
    field: str, value: str | int
) -> None:
    async def scenario(session: AsyncSession) -> None:
        row = _sample()
        setattr(row, field, value)
        session.add(row)
        with pytest.raises(IntegrityError):
            await session.commit()

    _run(scenario)


def test_events_can_be_read_back() -> None:
    async def scenario(session: AsyncSession) -> int:
        session.add(_sample())
        await session.commit()
        return len((await session.execute(select(AuditEvent))).scalars().all())

    assert _run(scenario) == 1


# --------------------------------------------------------------------------- #
# Append-only
# --------------------------------------------------------------------------- #
def test_changing_a_loaded_event_is_rejected() -> None:
    async def scenario(session: AsyncSession) -> None:
        row = _sample()
        session.add(row)
        await session.commit()
        row.outcome = AuditOutcome.FAILED.value
        with pytest.raises(AuditImmutableError):
            await session.commit()

    _run(scenario)


def test_deleting_a_loaded_event_is_rejected() -> None:
    async def scenario(session: AsyncSession) -> None:
        row = _sample()
        session.add(row)
        await session.commit()
        await session.delete(row)
        with pytest.raises(AuditImmutableError):
            await session.commit()

    _run(scenario)


def _orm_update() -> Update:
    return update(AuditEvent).values(outcome=AuditOutcome.FAILED.value)


def _orm_delete() -> Delete:
    return delete(AuditEvent)


def _table_update() -> Update:
    return update(_AUDIT_TABLE).values(outcome=AuditOutcome.FAILED.value)


def _table_delete() -> Delete:
    return delete(_AUDIT_TABLE)


@pytest.mark.parametrize(
    "make_statement",
    [_orm_update, _orm_delete, _table_update, _table_delete],
    ids=["orm-update", "orm-delete", "table-update", "table-delete"],
)
def test_bulk_statements_aimed_at_the_audit_table_are_rejected(
    make_statement: Callable[[], Update | Delete],
) -> None:
    async def scenario(session: AsyncSession) -> None:
        session.add(_sample())
        await session.commit()
        with pytest.raises(AuditImmutableError):
            await session.execute(make_statement())

    _run(scenario)


def test_the_guard_does_not_block_statements_on_other_tables() -> None:
    scratch = Table(
        "scratch", MetaData(), Column("id", Integer, primary_key=True), Column("v", Integer)
    )

    async def scenario(session: AsyncSession) -> int:
        await session.run_sync(lambda sync_session: scratch.create(sync_session.connection()))
        await session.execute(scratch.insert().values(id=1, v=1))
        await session.execute(update(scratch).values(v=2))
        await session.execute(delete(scratch))
        return len((await session.execute(select(scratch))).all())

    assert _run(scenario) == 0
