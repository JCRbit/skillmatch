"""Questions the interview prepares from the authorized context (A-03).

A question is never invented from nothing: it comes from the role profile the candidate chose,
and it says which skill it explores. That is what makes the flow auditable — for every question
there is a source, and the source is a versioned document of the repository, not a model's
improvisation.
"""

from dataclasses import dataclass
from typing import Final

from skillmatch.modules.role_profiles import RoleProfile, RoleProfiles, load_role_profiles

MAX_QUESTIONS: Final = 5
"""Upper bound of questions per interview.

Small on purpose: a junior candidate is not interviewed for an hour by a script, and a short flow
is one a human can review without skimming.
"""


@dataclass(frozen=True)
class Question:
    """One question, tied to the skill it explores and to the profile it came from.

    Attributes:
        question_id: Stable identifier, derived from the role and the skill, so the same profile
            always produces the same id.
        text: The question a human would ask.
        skill: Skill of the role profile the question is about.
        source: Versioned document the question was derived from.
    """

    question_id: str
    text: str
    skill: str
    source: str


@dataclass(frozen=True)
class QuestionSet:
    """The questions of one interview, with the versions they were built from.

    Attributes:
        role_id: Role the questions belong to.
        profile_version: Version of the role profiles document.
        taxonomy_version: Version of the skills taxonomy the profile was validated against.
        questions: The questions, in the order they are asked.
    """

    role_id: str
    profile_version: int
    taxonomy_version: int
    questions: tuple[Question, ...]


class UnknownRoleError(ValueError):
    """The requested role does not exist in the versioned profiles, or has no skills to ask about.

    It covers both because both mean the same thing to a caller: there is no question to prepare.
    """


_TEMPLATES: Final = (
    "Cuéntame qué has hecho con «{skill}» y qué decisiones tomaste tú.",
    "Describe un problema real que resolvieras con «{skill}» y cómo lo comprobaste.",
    "¿Qué harías con «{skill}» en un proyecto nuevo y qué dejarías fuera?",
    "¿Qué es lo que peor se te da de «{skill}» y qué has hecho para mejorarlo?",
    "¿Cómo sabrías que tu trabajo con «{skill}» está bien hecho?",
)
"""Question shapes, reused across skills so the wording is reviewable in one place."""


def _role(profiles: RoleProfiles, role_id: str) -> RoleProfile:
    """Return the requested role profile.

    Args:
        profiles: The loaded, versioned profiles.
        role_id: Role the interview is about.

    Returns:
        The role profile.

    Raises:
        UnknownRoleError: No profile has that id.
    """
    for profile in profiles.profiles:
        if profile.role_id == role_id:
            return profile
    raise UnknownRoleError(role_id)


def prepare_questions(
    role_id: str,
    *,
    limit: int = MAX_QUESTIONS,
    profiles: RoleProfiles | None = None,
) -> QuestionSet:
    """Build the question set of one role from the versioned profile.

    The essential skills come first: they are what the role cannot do without, so they are what an
    interview has to explore when there is only time for a few questions.

    Args:
        role_id: Role the interview is about.
        limit: Maximum number of questions.
        profiles: Profiles to use. Defaults to the versioned document shipped with the package.

    Returns:
        The question set, with the versions it was built from.

    Raises:
        UnknownRoleError: No profile has that id.
    """
    resolved = profiles or load_role_profiles()
    profile = _role(resolved, role_id)

    skills = list(profile.essential_skills)
    if not skills:
        # A profile without essential skills is a data error, but the flow must still answer
        # something reviewable instead of crashing: the desirable ones are the fallback.
        skills = list(profile.desirable_skills)
    if not skills:
        raise UnknownRoleError(f"{profile.role_id} has no skills to ask about")

    questions: list[Question] = []
    for index, skill in enumerate(skills[: max(1, limit)]):
        template = _TEMPLATES[index % len(_TEMPLATES)]
        questions.append(
            Question(
                question_id=f"{profile.role_id}:{index + 1}",
                text=template.format(skill=skill),
                skill=skill,
                source=f"role_profiles_v{resolved.profile_version}.json",
            )
        )

    return QuestionSet(
        role_id=profile.role_id,
        profile_version=resolved.profile_version,
        taxonomy_version=resolved.taxonomy_version,
        questions=tuple(questions),
    )


__all__: tuple[str, ...] = (
    "MAX_QUESTIONS",
    "Question",
    "QuestionSet",
    "UnknownRoleError",
    "prepare_questions",
)
