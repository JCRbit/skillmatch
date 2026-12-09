"""Consent-scoped candidate inputs and blind projections for matching."""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.candidates.models import (
    CandidateConsent,
    CandidateProfile,
    CandidateProjectEvidence,
    CandidateSkill,
)
from skillmatch.modules.candidates.projection import ProjectionStage, project_profile


@dataclass(slots=True)
class CandidateSkillMatchData:
    """Declared skill fields consumed by the deterministic fit-card engine."""

    id: int
    name: str
    name_key: str
    level: str
    updated_at: datetime | None


@dataclass(slots=True)
class CandidateEvidenceMatchData:
    """Reviewed evidence fields consumed by the deterministic fit-card engine."""

    id: int
    canonical_id: str
    skill_label: str
    status: str
    updated_at: datetime | None
    created_at: datetime | None


@dataclass(frozen=True, slots=True)
class CandidateMatchData:
    """Minimal candidate inputs plus an optional consent-scoped public projection."""

    candidate_id: int
    skills: tuple[CandidateSkillMatchData, ...]
    evidences: tuple[CandidateEvidenceMatchData, ...]
    work_modes: tuple[str, ...]
    contract_types: tuple[str, ...]
    preferred_locations: tuple[str, ...]
    projection: Mapping[str, object] | None = None


def _skill_data(rows: Sequence[CandidateSkill]) -> tuple[CandidateSkillMatchData, ...]:
    return tuple(
        CandidateSkillMatchData(
            id=row.id,
            name=row.name,
            name_key=row.name_key,
            level=row.level,
            updated_at=row.updated_at,
        )
        for row in rows
    )


def _evidence_data(
    rows: Sequence[CandidateProjectEvidence],
) -> tuple[CandidateEvidenceMatchData, ...]:
    return tuple(
        CandidateEvidenceMatchData(
            id=row.id,
            canonical_id=row.canonical_id,
            skill_label=row.skill_label,
            status=row.status,
            updated_at=row.updated_at,
            created_at=row.created_at,
        )
        for row in rows
    )


async def _load_match_data(
    session: AsyncSession,
    profile: CandidateProfile,
    *,
    consents: Sequence[CandidateConsent],
    project_for_discovery: bool,
) -> CandidateMatchData:
    """Build match inputs and, when permitted, the existing allowlisted projection."""
    skills_result = await session.execute(
        select(CandidateSkill)
        .where(CandidateSkill.candidate_id == profile.id)
        .order_by(CandidateSkill.name_key)
    )
    skills = tuple(skills_result.scalars().all())
    evidence_result = await session.execute(
        select(CandidateProjectEvidence)
        .where(CandidateProjectEvidence.candidate_id == profile.id)
        .order_by(CandidateProjectEvidence.id)
    )
    evidences = tuple(evidence_result.scalars().all())
    granted = {consent.purpose for consent in consents if consent.granted}
    projection = (
        project_profile(
            profile,
            skills,
            stage=ProjectionStage.DISCOVERY,
            location_consented="location" in granted,
            skills_consented="skills" in granted,
        )
        if project_for_discovery
        else None
    )
    return CandidateMatchData(
        candidate_id=profile.id,
        skills=_skill_data(skills),
        evidences=_evidence_data(evidences),
        work_modes=tuple(profile.work_modes),
        contract_types=tuple(profile.contract_types),
        preferred_locations=tuple(profile.preferred_locations),
        projection=projection,
    )


async def _consents_for(
    session: AsyncSession, candidate_ids: Sequence[int]
) -> dict[int, tuple[CandidateConsent, ...]]:
    """Load consent rows for a bounded set of candidate profiles."""
    if not candidate_ids:
        return {}
    result = await session.execute(
        select(CandidateConsent)
        .where(CandidateConsent.candidate_id.in_(candidate_ids))
        .order_by(CandidateConsent.candidate_id)
    )
    grouped: dict[int, list[CandidateConsent]] = defaultdict(list)
    for consent in result.scalars().all():
        grouped[consent.candidate_id].append(consent)
    return {candidate_id: tuple(rows) for candidate_id, rows in grouped.items()}


async def get_own_candidate_match_data(
    session: AsyncSession, user_id: int
) -> CandidateMatchData | None:
    """Load a caller's own profile and fit-card inputs, without a discovery projection."""
    result = await session.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        return None
    consents = await _consents_for(session, [profile.id])
    return await _load_match_data(
        session,
        profile,
        consents=consents.get(profile.id, ()),
        project_for_discovery=False,
    )


async def get_discoverable_candidate_match_data(
    session: AsyncSession, candidate_id: int
) -> CandidateMatchData | None:
    """Load match inputs only while discovery visibility and consent are both enabled."""
    discovery_granted = select(CandidateConsent.id).where(
        CandidateConsent.candidate_id == CandidateProfile.id,
        CandidateConsent.purpose == "discovery",
        CandidateConsent.granted.is_(True),
    )
    result = await session.execute(
        select(CandidateProfile).where(
            CandidateProfile.id == candidate_id,
            CandidateProfile.discoverable.is_(True),
            discovery_granted.exists(),
        )
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        return None
    consents = await _consents_for(session, [profile.id])
    return await _load_match_data(
        session,
        profile,
        consents=consents.get(profile.id, ()),
        project_for_discovery=True,
    )


async def list_discoverable_candidate_match_data(
    session: AsyncSession,
    *,
    offset: int,
    limit: int,
    candidate_ids: Sequence[int] | None = None,
) -> Sequence[CandidateMatchData]:
    """List a bounded page of candidates who explicitly allow discovery.

    When ``candidate_ids`` is supplied, the result is restricted to that set. This lets a caller
    reuse the same consent-safe projection for a known, bounded group without loading profiles
    that did not take the relevant action.
    """
    discovery_granted = select(CandidateConsent.id).where(
        CandidateConsent.candidate_id == CandidateProfile.id,
        CandidateConsent.purpose == "discovery",
        CandidateConsent.granted.is_(True),
    )
    statement = select(CandidateProfile).where(
        CandidateProfile.discoverable.is_(True), discovery_granted.exists()
    )
    if candidate_ids is not None:
        if not candidate_ids:
            return ()
        statement = statement.where(CandidateProfile.id.in_(candidate_ids))
    profile_result = await session.execute(
        statement.order_by(CandidateProfile.id).offset(offset).limit(limit)
    )
    profiles = tuple(profile_result.scalars().all())
    if not profiles:
        return ()

    ids = [profile.id for profile in profiles]
    consents_by_candidate = await _consents_for(session, ids)
    skills_result = await session.execute(
        select(CandidateSkill)
        .where(CandidateSkill.candidate_id.in_(ids))
        .order_by(CandidateSkill.candidate_id, CandidateSkill.name_key)
    )
    skills_by_candidate: dict[int, list[CandidateSkill]] = defaultdict(list)
    for skill in skills_result.scalars().all():
        skills_by_candidate[skill.candidate_id].append(skill)
    evidence_result = await session.execute(
        select(CandidateProjectEvidence)
        .where(CandidateProjectEvidence.candidate_id.in_(ids))
        .order_by(CandidateProjectEvidence.candidate_id, CandidateProjectEvidence.id)
    )
    evidences_by_candidate: dict[int, list[CandidateProjectEvidence]] = defaultdict(list)
    for evidence in evidence_result.scalars().all():
        evidences_by_candidate[evidence.candidate_id].append(evidence)

    result_data: list[CandidateMatchData] = []
    for profile in profiles:
        skills = skills_by_candidate.get(profile.id, [])
        consents = consents_by_candidate.get(profile.id, ())
        granted = {consent.purpose for consent in consents if consent.granted}
        result_data.append(
            CandidateMatchData(
                candidate_id=profile.id,
                skills=_skill_data(skills),
                evidences=_evidence_data(evidences_by_candidate.get(profile.id, [])),
                work_modes=tuple(profile.work_modes),
                contract_types=tuple(profile.contract_types),
                preferred_locations=tuple(profile.preferred_locations),
                projection=project_profile(
                    profile,
                    skills,
                    stage=ProjectionStage.DISCOVERY,
                    location_consented="location" in granted,
                    skills_consented="skills" in granted,
                ),
            )
        )
    return tuple(result_data)
