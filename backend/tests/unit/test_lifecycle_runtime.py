"""One-shot API execution of the durable deletion queue."""

import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from skillmatch import lifecycle_runtime
from skillmatch.core.config import Environment, Settings
from skillmatch.modules.lifecycle import RunSummary


def test_runtime_processes_one_bounded_batch(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(environment=Environment.LOCAL)
    processor = Mock()
    processor.run_once = AsyncMock(return_value=RunSummary(claimed=2, completed=2))
    monkeypatch.setattr(lifecycle_runtime, "get_settings", lambda: settings)
    monkeypatch.setattr(lifecycle_runtime, "CandidateResidueAdapter", Mock())
    monkeypatch.setattr(lifecycle_runtime, "DeletionProcessor", Mock(return_value=processor))

    asyncio.run(lifecycle_runtime.process_pending_deletions())

    processor.run_once.assert_awaited_once_with()


def test_runtime_swallows_processor_failure_for_later_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(environment=Environment.LOCAL)
    processor = Mock()
    processor.run_once = AsyncMock(side_effect=RuntimeError("database is unavailable"))
    monkeypatch.setattr(lifecycle_runtime, "get_settings", lambda: settings)
    monkeypatch.setattr(lifecycle_runtime, "CandidateResidueAdapter", Mock())
    monkeypatch.setattr(lifecycle_runtime, "DeletionProcessor", Mock(return_value=processor))

    asyncio.run(lifecycle_runtime.process_pending_deletions())

    processor.run_once.assert_awaited_once_with()
