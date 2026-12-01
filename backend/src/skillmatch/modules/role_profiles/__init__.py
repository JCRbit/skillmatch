"""Public API for versioned role profiles."""

from skillmatch.modules.role_profiles.profiles import (
    ReferenceCompetency,
    RoleProfile,
    RoleProfiles,
    RoleProfilesError,
    TypicalSkillGroup,
    load_role_profiles,
)

__all__ = [
    "ReferenceCompetency",
    "RoleProfile",
    "RoleProfiles",
    "RoleProfilesError",
    "TypicalSkillGroup",
    "load_role_profiles",
]
