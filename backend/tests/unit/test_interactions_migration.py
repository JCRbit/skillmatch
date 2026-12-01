"""The interactions migration: chained, single head, and in step with the models.

A plain unit test rather than a database one: ``alembic check`` in CI is what proves the revision
and the ORM agree on every table and column, and it runs against PostgreSQL, where a missing column
is visible. This file keeps the cheap checks that run on every local pytest run.
"""

from pathlib import Path

from alembic.config import Config
from alembic.script import Script, ScriptDirectory

from skillmatch.modules.audit import AuditAction, AuditResourceType
from skillmatch.modules.interactions import InterestActor, InterestState, MatchState

BACKEND_ROOT = Path(__file__).resolve().parents[2]
INTERACTIONS_REVISION = "f6a7b8c9d0e1"
PREVIOUS_REVISION = "e5f6a7b8c9d0"
WIDENING_REVISION = "a7b8c9d0e1f2"


def _script_directory() -> ScriptDirectory:
    return ScriptDirectory.from_config(Config(str(BACKEND_ROOT / "alembic.ini")))


def _interactions_revision() -> Script:
    revision = _script_directory().get_revision(INTERACTIONS_REVISION)
    assert isinstance(revision, Script)
    return revision


def test_the_interactions_migration_is_chained_on_the_outbox_migration() -> None:
    assert _interactions_revision().down_revision == PREVIOUS_REVISION


def test_the_widening_revision_is_the_single_head() -> None:
    assert _script_directory().get_heads() == [WIDENING_REVISION]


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
