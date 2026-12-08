"""Deterministic candidate profile assistance (A-07)."""

from skillmatch.modules.agent_assist.schemas import (
    ProfileAssistanceRead,
    ProfileImprovementRead,
)
from skillmatch.modules.candidates.service import CandidateService


class ProfileAssistanceService:
    """Build editable profile suggestions and a cover letter from candidate data."""

    async def generate(
        self,
        candidate_service: CandidateService,
        user_id: int,
    ) -> ProfileAssistanceRead:
        """Generate assistance using only the authenticated candidate's own data."""
        profile = await candidate_service.get_profile(user_id)
        skills = await candidate_service.list_skills(user_id)
        projects = await candidate_service.list_projects(user_id)

        suggestions: list[ProfileImprovementRead] = []
        if not profile.summary:
            suggestions.append(
                ProfileImprovementRead(
                    section="summary",
                    suggestion=(
                        "Añade un resumen que describa tus intereses y objetivos "
                        "profesionales."
                    ),
                    reason="Tu perfil todavía no incluye un resumen.",
                )
            )
        if not skills:
            suggestions.append(
                ProfileImprovementRead(
                    section="skills",
                    suggestion="Añade las habilidades que hayas adquirido y puedas describir.",
                    reason="Tu perfil todavía no contiene habilidades declaradas.",
                )
            )
        if not projects:
            suggestions.append(
                ProfileImprovementRead(
                    section="projects",
                    suggestion="Añade proyectos propios o académicos y describe tu contribución.",
                    reason="Tu perfil todavía no contiene proyectos.",
                )
            )

        letter_parts = ["Hola,", ""]
        if profile.display_name:
            letter_parts.append(f"Soy {profile.display_name}.")
        if profile.summary:
            letter_parts.extend([profile.summary, ""])
        if skills:
            letter_parts.append(
                "Entre las habilidades que he declarado se encuentran: "
                + ", ".join(skill.name for skill in skills)
                + "."
            )
        if projects:
            letter_parts.append("Algunos de mis proyectos:")
            letter_parts.extend(
                f"- {project.name}" for project in projects
            )
        letter_parts.extend(["", "Un saludo,"])
        if profile.display_name:
            letter_parts.append(profile.display_name)

        return ProfileAssistanceRead(
            suggestions=tuple(suggestions),
            cover_letter_draft="\n".join(letter_parts),
            sources=tuple(
                source
                for source, has_data in (
                    ("profile", bool(profile.display_name or profile.summary)),
                    ("declared_skills", bool(skills)),
                    ("projects", bool(projects)),
                )
                if has_data
            ),
        )
