"""Unit tests for deterministic candidate profile assistance (A-07)."""

from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

import pytest

from skillmatch.modules.agent_assist.service import ProfileAssistanceService
from skillmatch.modules.candidates import CandidateService


@pytest.mark.anyio
async def test_generate_uses_only_candidate_profile_skills_and_projects() -> None:
    candidate_service = SimpleNamespace(
        get_profile=AsyncMock(
            return_value=SimpleNamespace(
                display_name="Ana Dev",
                summary="Junior backend developer.",
            )
        ),
        list_skills=AsyncMock(
            return_value=[
                SimpleNamespace(name="Python"),
                SimpleNamespace(name="FastAPI"),
            ]
        ),
        list_projects=AsyncMock(
            return_value=[
                SimpleNamespace(name="SkillMatch"),
            ]
        ),
    )

    result = await ProfileAssistanceService().generate(
        cast("CandidateService", candidate_service), 42
    )

    assert result.suggestions == ()
    assert "Ana Dev" in result.cover_letter_draft
    assert "Junior backend developer." in result.cover_letter_draft
    assert "Python, FastAPI" in result.cover_letter_draft
    assert "SkillMatch" in result.cover_letter_draft
    assert result.sources == ("profile", "declared_skills", "projects")
    candidate_service.get_profile.assert_awaited_once_with(42)
    candidate_service.list_skills.assert_awaited_once_with(42)
    candidate_service.list_projects.assert_awaited_once_with(42)


@pytest.mark.anyio
async def test_generate_suggests_missing_profile_sections() -> None:
    candidate_service = SimpleNamespace(
        get_profile=AsyncMock(return_value=SimpleNamespace(display_name=None, summary=None)),
        list_skills=AsyncMock(return_value=[]),
        list_projects=AsyncMock(return_value=[]),
    )

    result = await ProfileAssistanceService().generate(
        cast("CandidateService", candidate_service), 42
    )

    assert {item.section for item in result.suggestions} == {
        "summary",
        "skills",
        "projects",
    }
    assert result.cover_letter_draft.startswith("Hola,")
    assert result.sources == ()
