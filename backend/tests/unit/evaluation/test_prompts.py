"""Tests for the versioned interview prompt registry."""

import pytest

from skillmatch.modules.evaluation.prompts import (
    PromptRegistryError,
    _parse_prompt,
    load_prompt_registry,
)


def test_prompt_registry_loads_expected_version_and_prompts() -> None:
    registry = load_prompt_registry()

    assert registry.schema_version == 1
    assert registry.registry_version == 1
    assert len(registry.prompts) == 3


def test_prompt_ids_are_unique() -> None:
    registry = load_prompt_registry()
    prompt_ids = [prompt.prompt_id for prompt in registry.prompts]

    assert len(prompt_ids) == len(set(prompt_ids))


def test_all_prompts_have_semantic_versions_and_sha256() -> None:
    registry = load_prompt_registry()

    for prompt in registry.prompts:
        assert prompt.version == "1.0.0"
        assert len(prompt.sha256) == 64
        assert all(character in "0123456789abcdef" for character in prompt.sha256)


def test_prompts_cover_preparation_analysis_and_feedback() -> None:
    registry = load_prompt_registry()
    prompt_ids = {prompt.prompt_id for prompt in registry.prompts}

    assert prompt_ids == {
        "interview_question_preparation",
        "interview_response_analysis",
        "interview_feedback_generation",
    }


def test_prompts_include_human_review_and_no_automated_decisions() -> None:
    registry = load_prompt_registry()

    combined_content = " ".join(prompt.content.lower() for prompt in registry.prompts)

    assert "revisión humana" in combined_content
    assert "decisiones" in combined_content


def test_prompt_parser_rejects_modified_content_hash() -> None:
    registry = load_prompt_registry()
    prompt = registry.prompts[0]
    tampered = {
        "prompt_id": prompt.prompt_id,
        "version": prompt.version,
        "description": prompt.description,
        "content": prompt.content + " Texto añadido.",
        "sha256": prompt.sha256,
    }

    with pytest.raises(PromptRegistryError, match="SHA-256 mismatch"):
        _parse_prompt(tampered, 0)


def test_prompt_parser_rejects_invalid_semantic_version() -> None:
    registry = load_prompt_registry()
    prompt = registry.prompts[0]
    invalid_version = {
        "prompt_id": prompt.prompt_id,
        "version": "v1",
        "description": prompt.description,
        "content": prompt.content,
        "sha256": prompt.sha256,
    }

    with pytest.raises(PromptRegistryError, match="semantic versioning"):
        _parse_prompt(invalid_version, 0)


def test_prompt_parser_rejects_unknown_fields() -> None:
    registry = load_prompt_registry()
    prompt = registry.prompts[0]
    invalid_record = {
        "prompt_id": prompt.prompt_id,
        "version": prompt.version,
        "description": prompt.description,
        "content": prompt.content,
        "sha256": prompt.sha256,
        "unexpected": True,
    }

    with pytest.raises(PromptRegistryError, match="unknown fields"):
        _parse_prompt(invalid_record, 0)
