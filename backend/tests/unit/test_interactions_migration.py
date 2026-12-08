"""The interactions migration: chained, single head, and in step with the models.

A plain unit test rather than a database one: ``alembic check`` in CI is what proves the revision
and the ORM agree on every table and column, and it runs against PostgreSQL, where a missing column
is visible. This file keeps the cheap checks that run on every local pytest run.
"""

from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import Script, ScriptDirectory
from sqlalchemy import create_engine, text

from skillmatch.modules.audit import AuditAction, AuditResourceType
from skillmatch.modules.interactions import InterestActor, InterestState, MatchState

BACKEND_ROOT = Path(__file__).resolve().parents[2]
INTERACTIONS_REVISION = "f6a7b8c9d0e1"
PREVIOUS_REVISION = "e5f6a7b8c9d0"
WIDENING_REVISION = "a7b8c9d0e1f2"
CONTACT_RELEASE_REVISION = "c7d8e9f0a1b2"
MATCH_RUN_IDEMPOTENCY_REVISION = "e2f3a4b5c6d7"
AUTH_RECOVERY_REVISION = "b3f4c5d6e7a8"
CROSS_FUNCTIONAL_EXPERIENCE_REVISION = "8ba2f83be565"
EXPECTED_HEAD_REVISION = "f1a2b3c4d5e6"


def _script_directory() -> ScriptDirectory:
    return ScriptDirectory.from_config(Config(str(BACKEND_ROOT / "alembic.ini")))


def _interactions_revision() -> Script:
    revision = _script_directory().get_revision(INTERACTIONS_REVISION)
    assert isinstance(revision, Script)
    return revision


def test_the_interactions_migration_is_chained_on_the_outbox_migration() -> None:
    assert _interactions_revision().down_revision == PREVIOUS_REVISION


def test_the_migration_chain_has_a_single_head() -> None:
    assert _script_directory().get_heads() == [EXPECTED_HEAD_REVISION]


def test_contact_release_migration_follows_the_audit_vocabulary_revision() -> None:
    revision = _script_directory().get_revision(CONTACT_RELEASE_REVISION)
    assert isinstance(revision, Script)

    assert revision.down_revision == WIDENING_REVISION


def test_contact_release_migration_hides_existing_active_match_contacts() -> None:
    revision = _script_directory().get_revision(CONTACT_RELEASE_REVISION)
    assert isinstance(revision, Script)
    engine = create_engine("sqlite://")

    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE mutual_matches (state TEXT NOT NULL, contact_released BOOLEAN NOT NULL)"
        )
        connection.execute(
            text("INSERT INTO mutual_matches VALUES (:state, :released)"),
            [
                {"state": "active", "released": True},
                {"state": "closed", "released": False},
            ],
        )
        with Operations.context(MigrationContext.configure(connection)):
            revision.module.upgrade()
        assert (
            connection.execute(
                text("SELECT contact_released FROM mutual_matches WHERE state = 'active'")
            ).scalar_one()
            == 0
        )
        assert (
            connection.execute(
                text("SELECT contact_released FROM mutual_matches WHERE state = 'closed'")
            ).scalar_one()
            == 0
        )


def test_the_widening_revision_is_chained_on_the_interactions_migration() -> None:
    widener = _script_directory().get_revision(WIDENING_REVISION)
    assert isinstance(widener, Script)

    assert widener.down_revision == INTERACTIONS_REVISION
    assert tuple(member.value for member in AuditAction) == widener.module.ACTIONS
    assert tuple(member.value for member in AuditResourceType) == widener.module.RESOURCE_TYPES


def test_the_frozen_vocabularies_in_the_migration_match_the_model() -> None:
    """A value added to a model without adding it to the revision leaves the schema behind."""
    migration = _interactions_revision().module

    assert tuple(member.value for member in InterestActor) == migration.INTEREST_ACTORS
    assert tuple(member.value for member in InterestState) == migration.INTEREST_STATES
    assert tuple(member.value for member in MatchState) == migration.MATCH_STATES
