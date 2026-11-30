import json
from dataclasses import FrozenInstanceError
from importlib import resources
from io import StringIO

import pytest

from skillmatch.modules.role_profiles import (
    RoleProfile,
    load_role_profiles,
)
from skillmatch.modules.role_profiles import profiles as profiles_module
from skillmatch.modules.role_profiles.profiles import (
    RoleProfilesError,
    _parse_profile,
)


def mock_profiles_resource(
    monkeypatch: pytest.MonkeyPatch,
    content: str,
) -> None:
    class MockResource:
        def open(self, *_args: object, **_kwargs: object) -> StringIO:
            return StringIO(content)

    class MockPackage:
        def joinpath(self, *_args: str) -> MockResource:
            return MockResource()

    monkeypatch.setattr(
        resources,
        "files",
        lambda _: MockPackage(),
    )


def test_load_role_profiles_returns_three_profiles() -> None:
    role_profiles = load_role_profiles()

    assert len(role_profiles.profiles) == 3
    assert all(isinstance(profile, RoleProfile) for profile in role_profiles.profiles)


def test_role_profiles_are_immutable() -> None:
    role_profiles = load_role_profiles()

    with pytest.raises(FrozenInstanceError):
        RoleProfile.__setattr__(
            role_profiles.profiles[0],
            "name",
            "Modified profile",
        )


def test_role_profile_ids_are_unique() -> None:
    role_profiles = load_role_profiles()
    role_ids = [profile.role_id for profile in role_profiles.profiles]

    assert role_ids == ["backend", "frontend", "qa_automation"]
    assert len(role_ids) == len(set(role_ids))


def test_role_profiles_versions_are_preserved() -> None:
    role_profiles = load_role_profiles()

    assert role_profiles.schema_version == 1
    assert role_profiles.profile_version == 1
    assert role_profiles.taxonomy_version == 1


def test_unknown_skill_is_rejected() -> None:
    profile = {
        "role_id": "test",
        "name": "Test",
        "description": "Test profile",
        "demo_purpose": "Test purpose",
        "essential_skills": ["unknown_skill"],
        "desirable_skills": ["python"],
        "typical_skill_groups": [],
        "reference_competencies": [],
    }

    with pytest.raises(RoleProfilesError, match="unknown skills"):
        _parse_profile(profile, {"python"})


def test_duplicate_skills_across_categories_are_rejected() -> None:
    profile = {
        "role_id": "test",
        "name": "Test",
        "description": "Test profile",
        "demo_purpose": "Test purpose",
        "essential_skills": ["python"],
        "desirable_skills": ["python"],
        "typical_skill_groups": [],
        "reference_competencies": [],
    }

    with pytest.raises(RoleProfilesError, match="multiple categories"):
        _parse_profile(profile, {"python"})


def test_typical_skill_groups_are_parsed_without_requirement_threshold() -> None:
    profile = {
        "role_id": "test",
        "name": "Test",
        "description": "Test profile",
        "demo_purpose": "Test purpose",
        "essential_skills": ["python"],
        "desirable_skills": ["pytest"],
        "typical_skill_groups": [
            {
                "group_id": "languages",
                "description": "Common backend languages and runtimes",
                "skills": ["javascript"],
            }
        ],
        "reference_competencies": [],
    }

    parsed_profile = _parse_profile(
        profile,
        {"python", "pytest", "javascript"},
    )

    assert len(parsed_profile.typical_skill_groups) == 1
    assert parsed_profile.typical_skill_groups[0].group_id == "languages"
    assert parsed_profile.typical_skill_groups[0].skills == ("javascript",)


def test_duplicate_role_profile_ids_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original_parse_profile = profiles_module._parse_profile

    def duplicate_role_id(
        raw_profile: object,
        known_skill_ids: set[str],
    ) -> RoleProfile:
        profile = original_parse_profile(raw_profile, known_skill_ids)
        return RoleProfile(
            role_id="duplicate",
            name=profile.name,
            description=profile.description,
            demo_purpose=profile.demo_purpose,
            essential_skills=profile.essential_skills,
            typical_skill_groups=profile.typical_skill_groups,
            desirable_skills=profile.desirable_skills,
            reference_competencies=profile.reference_competencies,
        )

    monkeypatch.setattr(
        profiles_module,
        "_parse_profile",
        duplicate_role_id,
    )

    with pytest.raises(RoleProfilesError, match="identifiers must be unique"):
        load_role_profiles()


def test_unsupported_schema_version_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = {
        "schema_version": 2,
        "profile_version": 1,
        "taxonomy_version": 1,
        "profiles": [],
    }

    mock_profiles_resource(monkeypatch, json.dumps(document))

    with pytest.raises(RoleProfilesError, match="Unsupported schema version"):
        load_role_profiles()


def test_unsupported_taxonomy_version_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = {
        "schema_version": 1,
        "profile_version": 1,
        "taxonomy_version": 2,
        "profiles": [],
    }

    mock_profiles_resource(monkeypatch, json.dumps(document))

    with pytest.raises(RoleProfilesError, match="Unsupported taxonomy version"):
        load_role_profiles()


def test_invalid_json_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mock_profiles_resource(monkeypatch, "{invalid json")

    with pytest.raises(RoleProfilesError, match="Could not load"):
        load_role_profiles()


def test_empty_desirable_skills_are_allowed() -> None:
    profile = {
        "role_id": "test",
        "name": "Test profile",
        "description": "Test description",
        "demo_purpose": "Test purpose",
        "essential_skills": ["python"],
        "desirable_skills": [],
        "typical_skill_groups": [],
        "reference_competencies": [],
    }

    parsed_profile = _parse_profile(profile, {"python"})

    assert parsed_profile.desirable_skills == ()


def test_unknown_document_fields_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = {
        "schema_version": 1,
        "profile_version": 1,
        "taxonomy_version": 1,
        "profiles": [],
        "unexpected_field": "invalid",
    }

    mock_profiles_resource(monkeypatch, json.dumps(document))

    with pytest.raises(RoleProfilesError, match="Unknown fields"):
        load_role_profiles()


def test_unknown_profile_fields_are_rejected() -> None:
    profile = {
        "role_id": "test",
        "name": "Test profile",
        "description": "Test description",
        "demo_purpose": "Test purpose",
        "essential_skills": ["python"],
        "desirable_skills": [],
        "typical_skill_groups": [],
        "reference_competencies": [],
        "unexpected_field": "invalid",
    }

    with pytest.raises(RoleProfilesError, match="Unknown fields"):
        _parse_profile(profile, {"python"})


def test_unknown_typical_skill_group_fields_are_rejected() -> None:
    profile = {
        "typical_skill_groups": [
            {
                "group_id": "languages",
                "description": "Common backend languages",
                "skills": ["python"],
                "unexpected_field": "invalid",
            }
        ]
    }

    with pytest.raises(RoleProfilesError, match="Unknown fields"):
        profiles_module._parse_typical_skill_groups(profile)


def test_unknown_reference_competency_fields_are_rejected() -> None:
    profile = {
        "reference_competencies": [
            {
                "competency_id": "security",
                "name": "Security fundamentals",
                "description": "Basic security knowledge",
                "status": "not_in_taxonomy",
                "unexpected_field": "invalid",
            }
        ]
    }

    with pytest.raises(RoleProfilesError, match="Unknown fields"):
        profiles_module._parse_reference_competencies(profile)


def test_invalid_profile_version_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = {
        "schema_version": 1,
        "profile_version": 0,
        "taxonomy_version": 1,
        "profiles": [],
    }

    mock_profiles_resource(monkeypatch, json.dumps(document))

    with pytest.raises(RoleProfilesError, match="positive integer"):
        load_role_profiles()


def test_duplicate_typical_skill_group_ids_are_rejected() -> None:
    profile = {
        "typical_skill_groups": [
            {
                "group_id": "languages",
                "description": "Languages",
                "skills": ["python"],
            },
            {
                "group_id": "languages",
                "description": "Other languages",
                "skills": ["javascript"],
            },
        ]
    }

    with pytest.raises(RoleProfilesError, match="Duplicate typical skill group"):
        profiles_module._parse_typical_skill_groups(profile)


def test_invalid_reference_competency_status_is_rejected() -> None:
    profile = {
        "reference_competencies": [
            {
                "competency_id": "security",
                "name": "Security fundamentals",
                "description": "Basic security knowledge",
                "status": "unknown",
            }
        ]
    }

    with pytest.raises(RoleProfilesError, match="Invalid status"):
        profiles_module._parse_reference_competencies(profile)


def test_empty_profiles_list_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = {
        "schema_version": 1,
        "profile_version": 1,
        "taxonomy_version": 1,
        "profiles": [],
    }

    mock_profiles_resource(monkeypatch, json.dumps(document))

    with pytest.raises(RoleProfilesError, match="non-empty list"):
        load_role_profiles()
