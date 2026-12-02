"""The audit migration: one Alembic head, correctly chained, and in step with the model."""

from pathlib import Path

from alembic.config import Config
from alembic.script import Script, ScriptDirectory

from skillmatch.modules.audit import AuditAction, AuditActorRole, AuditOutcome, AuditResourceType

BACKEND_ROOT = Path(__file__).resolve().parents[2]
AUDIT_REVISION = "d4e5f6a7b8c9"
WIDENING_REVISION = "a7b8c9d0e1f2"
PREVIOUS_HEAD = "b2c3d4e5f6a7"


def _script_directory() -> ScriptDirectory:
    return ScriptDirectory.from_config(Config(str(BACKEND_ROOT / "alembic.ini")))


def _audit_revision() -> Script:
    revision = _script_directory().get_revision(AUDIT_REVISION)
    assert isinstance(revision, Script)
    return revision


def test_the_migration_chain_has_a_single_head() -> None:
    assert len(_script_directory().get_heads()) == 1


def test_the_audit_migration_is_chained_on_the_previous_head() -> None:
    assert _audit_revision().down_revision == PREVIOUS_HEAD


def test_the_audit_migration_is_reachable_from_the_head() -> None:
    reachable = {revision.revision for revision in _script_directory().walk_revisions()}

    assert AUDIT_REVISION in reachable


def test_the_frozen_vocabularies_in_the_migration_match_the_model() -> None:
    migration = _audit_revision().module
    widener = _script_directory().get_revision(WIDENING_REVISION)
    assert isinstance(widener, Script)

    assert tuple(member.value for member in AuditAction) == widener.module.ACTIONS
    assert tuple(member.value for member in AuditOutcome) == migration.AUDIT_OUTCOMES
    assert tuple(member.value for member in AuditResourceType) == widener.module.RESOURCE_TYPES
    assert tuple(member.value for member in AuditActorRole) == migration.AUDIT_ACTOR_ROLES


def test_the_widening_revision_only_adds_values() -> None:
    widener = _script_directory().get_revision(WIDENING_REVISION)
    assert isinstance(widener, Script)
    created = _audit_revision().module

    assert set(widener.module.PREVIOUS_ACTIONS) == set(created.AUDIT_ACTIONS)
    assert set(widener.module.ACTIONS) > set(created.AUDIT_ACTIONS)
    assert set(widener.module.PREVIOUS_RESOURCE_TYPES) == set(created.AUDIT_RESOURCE_TYPES)
    assert set(widener.module.RESOURCE_TYPES) > set(created.AUDIT_RESOURCE_TYPES)
