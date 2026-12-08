"""The outbox migration: chained on the audit migration and in step with the model."""

from pathlib import Path

from alembic.config import Config
from alembic.script import Script, ScriptDirectory

from skillmatch.modules.lifecycle import FailureCode, JobKind, JobState, PurgeScope, TargetState

BACKEND_ROOT = Path(__file__).resolve().parents[2]
OUTBOX_REVISION = "e5f6a7b8c9d0"
PREVIOUS_REVISION = "d4e5f6a7b8c9"


def _script_directory() -> ScriptDirectory:
    return ScriptDirectory.from_config(Config(str(BACKEND_ROOT / "alembic.ini")))


def _outbox_revision() -> Script:
    revision = _script_directory().get_revision(OUTBOX_REVISION)
    assert isinstance(revision, Script)
    return revision


def test_the_outbox_migration_is_chained_on_the_audit_migration() -> None:
    assert _outbox_revision().down_revision == PREVIOUS_REVISION


def test_the_whole_chain_is_linear_from_the_initial_revision() -> None:
    revisions = list(_script_directory().walk_revisions())

    # Allow a merge revision (tuple down_revision) when two heads are intentionally merged.
    def _ok(down: object) -> bool:
        if down is None or isinstance(down, str):
            return True
        return isinstance(down, (tuple, list)) and all(isinstance(x, str) for x in down)

    assert all(_ok(revision.down_revision) for revision in revisions)
    assert sum(revision.down_revision is None for revision in revisions) == 1


def test_the_frozen_vocabularies_in_the_migration_match_the_model() -> None:
    migration = _outbox_revision().module

    assert tuple(member.value for member in JobKind) == migration.JOB_KINDS
    assert tuple(member.value for member in PurgeScope) == migration.PURGE_SCOPES
    assert tuple(member.value for member in JobState) == migration.JOB_STATES
    assert tuple(member.value for member in TargetState) == migration.TARGET_STATES
    assert tuple(member.value for member in FailureCode) == migration.FAILURE_CODES
