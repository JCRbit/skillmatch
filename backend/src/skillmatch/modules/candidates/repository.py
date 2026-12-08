"""Persistence access of the candidates module.

The repository only reads and stages changes; committing, rolling back and every business rule
belong to :class:`skillmatch.modules.candidates.service.CandidateService`. Every query that
returns candidate data is scoped by the owner's ``user_id`` (or by a profile that was itself
loaded through it), so another candidate's rows are unreachable by construction.
"""

from collections.abc import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.candidates.models import (
    CandidateConsent,
    CandidateCrossFunctionalDeclaration,
    CandidateProfile,
    CandidateProject,
    CandidateProjectEvidence,
    CandidateProjectEvidenceAudit,
    CandidateSkill,
)


class CandidateRepository:
    """Queries and staged changes for candidate profiles and their skills."""

    def __init__(self, session: AsyncSession) -> None:
        """Bind the repository to the session of the current request."""
        self._session = session

    async def get_profile_by_user(self, user_id: int) -> CandidateProfile | None:
        """Return the profile owned by this user, if any."""
        result = await self._session.execute(
            select(CandidateProfile).where(CandidateProfile.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_profile_by_user_for_update(self, user_id: int) -> CandidateProfile | None:
        """Return the user's profile while locking its row for the current transaction."""
        result = await self._session.execute(
            select(CandidateProfile).where(CandidateProfile.user_id == user_id).with_for_update()
        )
        return result.scalar_one_or_none()

    def add(
        self,
        entity: (
            CandidateProfile
            | CandidateSkill
            | CandidateProject
            | CandidateProjectEvidence
            | CandidateProjectEvidenceAudit
            | CandidateCrossFunctionalDeclaration
        ),
    ) -> None:
        """Stage a new entity for insertion."""
        self._session.add(entity)

    async def delete_profile(self, profile: CandidateProfile) -> None:
        """Stage the deletion of a profile and of every row that depends on it.

        Dependents are removed explicitly instead of relying on ``ON DELETE CASCADE`` so the
        result is the same on every database, including SQLite without foreign-key enforcement.
        """
        await self.delete_candidate_dependents(profile.id)
        await self._session.delete(profile)

    async def delete_candidate_dependents(self, candidate_id: int) -> None:
        """Stage the deletion of everything that hangs from a candidate id, except the profile.

        Children go before parents: evidence history, evidences, projects, consents, skills.
        The statement set is idempotent, which lets the lifecycle destination reuse it to sweep
        rows left behind by an interrupted or buggy deletion.
        """
        project_ids = select(CandidateProject.id).where(
            CandidateProject.candidate_id == candidate_id
        )
        await self._session.execute(
            delete(CandidateProjectEvidenceAudit).where(
                CandidateProjectEvidenceAudit.project_id.in_(project_ids)
            )
        )
        await self._session.execute(
            delete(CandidateProjectEvidence).where(
                CandidateProjectEvidence.candidate_id == candidate_id
            )
        )
        await self._session.execute(
            delete(CandidateProject).where(CandidateProject.candidate_id == candidate_id)
        )
        await self._session.execute(
            delete(CandidateConsent).where(CandidateConsent.candidate_id == candidate_id)
        )
        await self._session.execute(
            delete(CandidateCrossFunctionalDeclaration).where(
                CandidateCrossFunctionalDeclaration.candidate_id == candidate_id
            )
        )
        await self._session.execute(
            delete(CandidateSkill).where(CandidateSkill.candidate_id == candidate_id)
        )

    async def count_candidate_dependents(self, candidate_id: int) -> int:
        """Count the rows that hang from a candidate id and should not outlive the profile.

        Evidence history is reached through its project, so it is not counted once the projects
        are gone; the deletion removes it before the projects.
        """
        counts = (
            select(func.count())
            .select_from(CandidateConsent)
            .where(CandidateConsent.candidate_id == candidate_id),
            select(func.count())
            .select_from(CandidateSkill)
            .where(CandidateSkill.candidate_id == candidate_id),
            select(func.count())
            .select_from(CandidateProject)
            .where(CandidateProject.candidate_id == candidate_id),
            select(func.count())
            .select_from(CandidateProjectEvidence)
            .where(CandidateProjectEvidence.candidate_id == candidate_id),
            select(func.count())
            .select_from(CandidateCrossFunctionalDeclaration)
            .where(CandidateCrossFunctionalDeclaration.candidate_id == candidate_id),
        )
        total = 0
        for statement in counts:
            total += (await self._session.execute(statement)).scalar_one()
        return total

    async def list_skills(self, profile_id: int) -> Sequence[CandidateSkill]:
        """Return the skills of a profile ordered by name."""
        result = await self._session.execute(
            select(CandidateSkill)
            .where(CandidateSkill.candidate_id == profile_id)
            .order_by(CandidateSkill.name_key)
        )
        return result.scalars().all()

    async def count_skills(self, profile_id: int) -> int:
        """Return how many skills a profile has declared."""
        result = await self._session.execute(
            select(func.count())
            .select_from(CandidateSkill)
            .where(CandidateSkill.candidate_id == profile_id)
        )
        return result.scalar_one()

    async def skill_name_exists(
        self, profile_id: int, name_key: str, *, excluding_skill_id: int | None = None
    ) -> bool:
        """Whether the profile already has a skill with this case-folded name."""
        statement = (
            select(func.count())
            .select_from(CandidateSkill)
            .where(
                CandidateSkill.candidate_id == profile_id,
                CandidateSkill.name_key == name_key,
            )
        )
        if excluding_skill_id is not None:
            statement = statement.where(CandidateSkill.id != excluding_skill_id)
        result = await self._session.execute(statement)
        return result.scalar_one() > 0

    async def get_skill_owner_id(self, skill_id: int) -> int | None:
        """Return the ``user_id`` that owns a skill, whoever is asking.

        Callers must pass the result to ``verify_resource_ownership`` before acting on the skill.
        """
        result = await self._session.execute(
            select(CandidateProfile.user_id)
            .join(CandidateSkill, CandidateSkill.candidate_id == CandidateProfile.id)
            .where(CandidateSkill.id == skill_id)
        )
        return result.scalar_one_or_none()

    async def get_owned_skill(self, skill_id: int, user_id: int) -> CandidateSkill | None:
        """Return a skill only if it belongs to this user's profile."""
        result = await self._session.execute(
            select(CandidateSkill)
            .join(CandidateProfile, CandidateSkill.candidate_id == CandidateProfile.id)
            .where(CandidateSkill.id == skill_id, CandidateProfile.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def delete_skill(self, skill: CandidateSkill) -> None:
        """Stage the deletion of one skill."""
        await self._session.delete(skill)

    # --------------------------------------------------------------------- projects (S-06)
    async def list_projects(self, profile_id: int) -> Sequence[CandidateProject]:
        """Return projects of a profile ordered by newest project date, then id."""
        result = await self._session.execute(
            select(CandidateProject)
            .where(CandidateProject.candidate_id == profile_id)
            .order_by(CandidateProject.project_date.desc(), CandidateProject.id.desc())
        )
        return result.scalars().all()

    async def get_project_owner_id(self, project_id: int) -> int | None:
        """Return the user_id that owns a project."""
        result = await self._session.execute(
            select(CandidateProfile.user_id)
            .join(CandidateProject, CandidateProject.candidate_id == CandidateProfile.id)
            .where(CandidateProject.id == project_id)
        )
        return result.scalar_one_or_none()

    async def get_owned_project(self, project_id: int, user_id: int) -> CandidateProject | None:
        """Return a project only if it belongs to this user's profile."""
        result = await self._session.execute(
            select(CandidateProject)
            .join(CandidateProfile, CandidateProject.candidate_id == CandidateProfile.id)
            .where(CandidateProject.id == project_id, CandidateProfile.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def delete_project(self, project: CandidateProject) -> None:
        """Stage deletion of a project together with its evidences and their history.

        They are removed explicitly, not through ``ON DELETE CASCADE``, so no evidence survives
        its project on a database that does not enforce foreign keys.
        """
        await self._session.execute(
            delete(CandidateProjectEvidenceAudit).where(
                CandidateProjectEvidenceAudit.project_id == project.id
            )
        )
        await self._session.execute(
            delete(CandidateProjectEvidence).where(
                CandidateProjectEvidence.project_id == project.id
            )
        )
        await self._session.delete(project)

    # --------------------------------------------------------------------- evidences (S-07)
    async def list_evidences(self, project_id: int) -> Sequence[CandidateProjectEvidence]:
        """Return evidences for a project."""
        result = await self._session.execute(
            select(CandidateProjectEvidence)
            .where(CandidateProjectEvidence.project_id == project_id)
            .order_by(CandidateProjectEvidence.id.asc())
        )
        return result.scalars().all()

    async def list_evidences_for_candidate(
        self, candidate_id: int
    ) -> Sequence[CandidateProjectEvidence]:
        """Return all evidences belonging to a candidate, ordered by id."""
        result = await self._session.execute(
            select(CandidateProjectEvidence)
            .where(CandidateProjectEvidence.candidate_id == candidate_id)
            .order_by(CandidateProjectEvidence.id.asc())
        )
        return result.scalars().all()

    async def get_evidence_owner_id(self, evidence_id: int) -> int | None:
        """Return user_id owner of an evidence."""
        result = await self._session.execute(
            select(CandidateProfile.user_id)
            .join(CandidateProject, CandidateProject.candidate_id == CandidateProfile.id)
            .join(
                CandidateProjectEvidence,
                CandidateProjectEvidence.project_id == CandidateProject.id,
            )
            .where(CandidateProjectEvidence.id == evidence_id)
        )
        return result.scalar_one_or_none()

    async def get_owned_evidence(
        self, evidence_id: int, user_id: int
    ) -> CandidateProjectEvidence | None:
        """Return an evidence only if owned by user."""
        result = await self._session.execute(
            select(CandidateProjectEvidence)
            .join(CandidateProject, CandidateProjectEvidence.project_id == CandidateProject.id)
            .join(CandidateProfile, CandidateProject.candidate_id == CandidateProfile.id)
            .where(
                CandidateProjectEvidence.id == evidence_id,
                CandidateProfile.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_evidence_by_project_canonical(
        self, project_id: int, canonical_id: str
    ) -> CandidateProjectEvidence | None:
        """Return evidence by project and canonical skill id."""
        result = await self._session.execute(
            select(CandidateProjectEvidence).where(
                CandidateProjectEvidence.project_id == project_id,
                CandidateProjectEvidence.canonical_id == canonical_id,
            )
        )
        return result.scalar_one_or_none()

    def add_audit(self, audit: CandidateProjectEvidenceAudit) -> None:
        """Stage an evidence audit record."""
        self._session.add(audit)

    async def list_evidence_audits(
        self, evidence_id: int
    ) -> Sequence[CandidateProjectEvidenceAudit]:
        """Return audit trail for an evidence."""
        result = await self._session.execute(
            select(CandidateProjectEvidenceAudit)
            .where(CandidateProjectEvidenceAudit.evidence_id == evidence_id)
            .order_by(CandidateProjectEvidenceAudit.id.asc())
        )
        return result.scalars().all()

    async def list_consents(self, profile_id: int) -> Sequence[CandidateConsent]:
        """Return the stored consent rows of a profile, ordered by purpose."""
        result = await self._session.execute(
            select(CandidateConsent)
            .where(CandidateConsent.candidate_id == profile_id)
            .order_by(CandidateConsent.purpose)
        )
        return result.scalars().all()

    async def get_consent(self, profile_id: int, purpose: str) -> CandidateConsent | None:
        """Return the stored decision for one purpose, if the candidate ever made one."""
        result = await self._session.execute(
            select(CandidateConsent).where(
                CandidateConsent.candidate_id == profile_id,
                CandidateConsent.purpose == purpose,
            )
        )
        return result.scalar_one_or_none()

    def add_consent(self, consent: CandidateConsent) -> None:
        """Stage a new consent row for insertion."""
        self._session.add(consent)

    async def get_cross_functional_declaration(
        self, profile_id: int
    ) -> CandidateCrossFunctionalDeclaration | None:
        """Return the cross-functional declaration of a candidate, if it exists."""
        result = await self._session.execute(
            select(CandidateCrossFunctionalDeclaration).where(
                CandidateCrossFunctionalDeclaration.candidate_id == profile_id
            )
        )
        return result.scalar_one_or_none()

    def add_cross_functional_declaration(
        self, declaration: CandidateCrossFunctionalDeclaration
    ) -> None:
        """Stage a new cross-functional declaration for insertion."""
        self._session.add(declaration)

    async def get_profile_by_id(self, profile_id: int) -> CandidateProfile | None:
        """Return a profile by its id, whoever owns it.

        Used by the pseudonymised projection, which is the only read that is not scoped to the
        owner: the caller must check that the profile is shared before building a response.
        """
        result = await self._session.execute(
            select(CandidateProfile).where(CandidateProfile.id == profile_id)
        )
        return result.scalar_one_or_none()
