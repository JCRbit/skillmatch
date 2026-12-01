"""Load and validate versioned role profiles."""

import json
from dataclasses import dataclass
from importlib import resources
from typing import Any

from skillmatch.modules.skills import load_taxonomy


class RoleProfilesError(ValueError):
    """Raised when the role profiles document is invalid."""


def _reject_unknown_fields(
    record: dict[str, Any],
    allowed_fields: set[str],
    context: str,
) -> None:
    """Reject fields that are not part of the expected schema."""
    unknown_fields = set(record) - allowed_fields

    if unknown_fields:
        raise RoleProfilesError(
            f"Unknown fields in {context}: {', '.join(sorted(unknown_fields))}."
        )


@dataclass(frozen=True)
class TypicalSkillGroup:
    """Represent a group of typical skills for a role."""

    group_id: str
    description: str
    skills: tuple[str, ...]


@dataclass(frozen=True)
class ReferenceCompetency:
    """Represent a competency not yet included in the skills taxonomy."""

    competency_id: str
    name: str
    description: str
    status: str


@dataclass(frozen=True)
class RoleProfile:
    """Represent a versioned junior role profile."""

    role_id: str
    name: str
    description: str
    demo_purpose: str
    essential_skills: tuple[str, ...]
    typical_skill_groups: tuple[TypicalSkillGroup, ...]
    desirable_skills: tuple[str, ...]
    reference_competencies: tuple[ReferenceCompetency, ...]


@dataclass(frozen=True)
class RoleProfiles:
    """Represent a versioned collection of role profiles."""

    schema_version: int
    profile_version: int
    taxonomy_version: int
    profiles: tuple[RoleProfile, ...]


def _require_string(record: dict[str, Any], field: str) -> str:
    """Return a non-empty string field."""
    value = record.get(field)

    if not isinstance(value, str) or not value.strip():
        raise RoleProfilesError(f"Missing or invalid field '{field}'.")

    return value.strip()


def _require_string_list(
    record: dict[str, Any],
    field: str,
    *,
    allow_empty: bool = False,
) -> tuple[str, ...]:
    """Return a list of unique, non-empty strings."""
    value = record.get(field)

    if not isinstance(value, list) or (not value and not allow_empty):
        raise RoleProfilesError(f"Field '{field}' must be a non-empty list.")

    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise RoleProfilesError(f"Field '{field}' contains an invalid value.")

    items = tuple(item.strip() for item in value)

    if len(items) != len(set(items)):
        raise RoleProfilesError(f"Field '{field}' contains duplicate values.")

    return items


def _require_version(document: dict[str, Any], field: str) -> int:
    """Return a positive integer version."""
    value = document.get(field)

    if type(value) is not int or value < 1:
        raise RoleProfilesError(f"Field '{field}' must be a positive integer.")

    return value


def _parse_typical_skill_groups(
    profile: dict[str, Any],
) -> tuple[TypicalSkillGroup, ...]:
    """Parse and validate groups of typical skills."""
    raw_groups = profile.get("typical_skill_groups")

    if not isinstance(raw_groups, list):
        raise RoleProfilesError("Field 'typical_skill_groups' must be a list.")

    groups: list[TypicalSkillGroup] = []
    group_ids: set[str] = set()

    for raw_group in raw_groups:
        if not isinstance(raw_group, dict):
            raise RoleProfilesError("Each typical skill group must be an object.")

        _reject_unknown_fields(
            raw_group,
            {"group_id", "description", "skills"},
            "typical skill group",
        )

        group_id = _require_string(raw_group, "group_id")
        description = _require_string(raw_group, "description")
        skills = _require_string_list(raw_group, "skills")

        if group_id in group_ids:
            raise RoleProfilesError(f"Duplicate typical skill group '{group_id}'.")

        group_ids.add(group_id)
        groups.append(
            TypicalSkillGroup(
                group_id=group_id,
                description=description,
                skills=skills,
            )
        )

    return tuple(groups)


def _parse_reference_competencies(
    profile: dict[str, Any],
) -> tuple[ReferenceCompetency, ...]:
    """Parse reference competencies outside the canonical taxonomy."""
    raw_competencies = profile.get("reference_competencies")

    if not isinstance(raw_competencies, list):
        raise RoleProfilesError("Field 'reference_competencies' must be a list.")

    competencies: list[ReferenceCompetency] = []
    competency_ids: set[str] = set()

    for raw_competency in raw_competencies:
        if not isinstance(raw_competency, dict):
            raise RoleProfilesError("Each reference competency must be an object.")

        _reject_unknown_fields(
            raw_competency,
            {"competency_id", "name", "description", "status"},
            "reference competency",
        )

        competency_id = _require_string(raw_competency, "competency_id")
        name = _require_string(raw_competency, "name")
        description = _require_string(raw_competency, "description")
        status = _require_string(raw_competency, "status")

        if competency_id in competency_ids:
            raise RoleProfilesError(f"Duplicate reference competency '{competency_id}'.")

        if status != "not_in_taxonomy":
            raise RoleProfilesError(f"Invalid status for reference competency '{competency_id}'.")

        competency_ids.add(competency_id)
        competencies.append(
            ReferenceCompetency(
                competency_id=competency_id,
                name=name,
                description=description,
                status=status,
            )
        )

    return tuple(competencies)


def _parse_profile(
    raw_profile: object,
    known_skill_ids: set[str],
) -> RoleProfile:
    """Parse and validate one role profile."""
    if not isinstance(raw_profile, dict):
        raise RoleProfilesError("Each role profile must be an object.")

    _reject_unknown_fields(
        raw_profile,
        {
            "role_id",
            "name",
            "description",
            "demo_purpose",
            "essential_skills",
            "typical_skill_groups",
            "desirable_skills",
            "reference_competencies",
        },
        "role profile",
    )

    role_id = _require_string(raw_profile, "role_id")
    name = _require_string(raw_profile, "name")
    description = _require_string(raw_profile, "description")
    demo_purpose = _require_string(raw_profile, "demo_purpose")
    essential_skills = _require_string_list(raw_profile, "essential_skills")
    desirable_skills = _require_string_list(
        raw_profile,
        "desirable_skills",
        allow_empty=True,
    )
    typical_groups = _parse_typical_skill_groups(raw_profile)
    reference_competencies = _parse_reference_competencies(raw_profile)

    all_profile_skills = list(essential_skills) + list(desirable_skills)

    for group in typical_groups:
        all_profile_skills.extend(group.skills)

    if len(all_profile_skills) != len(set(all_profile_skills)):
        raise RoleProfilesError(f"Profile '{role_id}' contains skills in multiple categories.")

    unknown_skills = set(all_profile_skills) - known_skill_ids

    if unknown_skills:
        raise RoleProfilesError(
            f"Profile '{role_id}' references unknown skills: {', '.join(sorted(unknown_skills))}."
        )

    return RoleProfile(
        role_id=role_id,
        name=name,
        description=description,
        demo_purpose=demo_purpose,
        essential_skills=essential_skills,
        typical_skill_groups=typical_groups,
        desirable_skills=desirable_skills,
        reference_competencies=reference_competencies,
    )


def load_role_profiles() -> RoleProfiles:
    """Load packaged role profiles and validate their taxonomy references."""
    resource = resources.files("skillmatch.modules.role_profiles").joinpath(
        "data", "role_profiles_v1.json"
    )

    try:
        with resource.open("r", encoding="utf-8") as file:
            document = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        raise RoleProfilesError("Could not load the role profiles document.") from error

    if not isinstance(document, dict):
        raise RoleProfilesError("The role profiles document must be an object.")

    _reject_unknown_fields(
        document,
        {"schema_version", "profile_version", "taxonomy_version", "profiles"},
        "role profiles document",
    )

    schema_version = _require_version(document, "schema_version")
    profile_version = _require_version(document, "profile_version")
    taxonomy_version = _require_version(document, "taxonomy_version")

    if schema_version != 1:
        raise RoleProfilesError(f"Unsupported schema version '{schema_version}'.")

    if taxonomy_version != 1:
        raise RoleProfilesError(f"Unsupported taxonomy version '{taxonomy_version}'.")

    raw_profiles = document.get("profiles")

    if not isinstance(raw_profiles, list) or not raw_profiles:
        raise RoleProfilesError("Field 'profiles' must be a non-empty list.")

    taxonomy = load_taxonomy()
    known_skill_ids = {skill.canonical_id for skill in taxonomy}

    profiles = tuple(_parse_profile(raw_profile, known_skill_ids) for raw_profile in raw_profiles)

    role_ids = [profile.role_id for profile in profiles]

    if len(role_ids) != len(set(role_ids)):
        raise RoleProfilesError("Role profile identifiers must be unique.")

    return RoleProfiles(
        schema_version=schema_version,
        profile_version=profile_version,
        taxonomy_version=taxonomy_version,
        profiles=profiles,
    )
