"""Persist and retrieve consent-scoped requirement-level match results."""

import hashlib
import json
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.core.errors import NotFoundError
from skillmatch.modules.candidates import (
    CandidateMatchData,
    CandidateProfileNotFoundError,
    CandidateProjection,
    CandidateRepository,
    get_discoverable_candidate_match_data,
    get_own_candidate_match_data,
    list_discoverable_candidate_match_data,
)
from skillmatch.modules.jobs import (
    VacancyMatchData,
    VacancyNotFoundError,
    find_open_vacancy,
    get_owned_open_vacancy_match_data,
    get_owned_vacancy_match_data,
    get_vacancy_match_data,
    list_open_vacancy_match_data,
)
from skillmatch.modules.matching.engine import CandidateSnapshot, build_fit_card
from skillmatch.modules.matching.models import MatchRun
from skillmatch.modules.matching.next_steps import (
    DEFAULT_STEP_COUNT,
    NextStepsPlan,
    build_next_steps_plan,
)
from skillmatch.modules.matching.schemas import (
    CandidateMatchRead,
    MatchFitCardRead,
    MatchRunRead,
    VacancyMatchRead,
    VacancyOpportunityRead,
)
from skillmatch.modules.matching.types import RULE_VERSION

_RESOURCE_NOT_FOUND = "Recurso no encontrado."


def _iso(value: datetime | None) -> str | None:
    """Render optional timestamps consistently for an input fingerprint."""
    return value.isoformat() if value is not None else None


def _fingerprint(candidate: CandidateMatchData, vacancy: VacancyMatchData) -> str:
    """Hash only the inputs that affect M-01's result or vacancy discoverability."""
    snapshot = {
        "rule_version": RULE_VERSION,
        "candidate": {
            "skills": [
                (skill.id, skill.name, skill.name_key, skill.level, _iso(skill.updated_at))
                for skill in candidate.skills
            ],
            "evidences": [
                (
                    evidence.id,
                    evidence.canonical_id,
                    evidence.skill_label,
                    evidence.status,
                    _iso(evidence.updated_at),
                    _iso(evidence.created_at),
                )
                for evidence in candidate.evidences
            ],
            "work_modes": candidate.work_modes,
            "contract_types": candidate.contract_types,
            "preferred_locations": candidate.preferred_locations,
        },
        "vacancy": {
            "essential_skills": vacancy.essential_skills,
            "desirable_skills": vacancy.desirable_skills,
            "seniority": vacancy.seniority,
            "location": vacancy.location,
            "work_mode": vacancy.work_mode,
            "contract_type": vacancy.contract_type,
            "salary_min": vacancy.salary_min,
            "salary_max": vacancy.salary_max,
            "status": vacancy.status,
        },
    }
    encoded = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _idempotency_key(
    candidate: CandidateMatchData, vacancy: VacancyMatchData, fingerprint: str
) -> str:
    """Key one ordinary run by the candidate, vacancy and matching input version."""
    payload = {
        "candidate_id": candidate.candidate_id,
        "vacancy_id": vacancy.id,
        "fingerprint": fingerprint,
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _candidate_snapshot(candidate: CandidateMatchData) -> CandidateSnapshot:
    """Adapt the candidates module's safe match data to the M-01 engine input."""
    return CandidateSnapshot(
        candidate_id=candidate.candidate_id,
        skills=candidate.skills,
        evidences=candidate.evidences,
        work_modes=candidate.work_modes,
        contract_types=candidate.contract_types,
        preferred_locations=candidate.preferred_locations,
    )


class MatchingService:
    """Application use cases for executing and querying M-02 match runs."""

    def __init__(self, session: AsyncSession) -> None:
        """Bind the service to one request-scoped database session."""
        self._session = session
        self._candidates = CandidateRepository(session)

    async def _run(
        self,
        candidate: CandidateMatchData,
        vacancy: VacancyMatchData,
        *,
        recompute: bool,
    ) -> MatchRunRead:
        """Reuse a current identical run, or append a new immutable result snapshot."""
        fingerprint = _fingerprint(candidate, vacancy)
        idempotency_key = _idempotency_key(candidate, vacancy, fingerprint)
        if not recompute:
            result = await self._session.execute(
                select(MatchRun).where(MatchRun.idempotency_key == idempotency_key).limit(1)
            )
            existing = result.scalar_one_or_none()
            if existing is not None:
                return MatchRunRead.from_run(existing, is_stale=False)

        fit_card = MatchFitCardRead.from_fit_card(
            build_fit_card(_candidate_snapshot(candidate), vacancy)
        )
        run = MatchRun(
            candidate_id=candidate.candidate_id,
            vacancy_id=vacancy.id,
            rule_version=RULE_VERSION,
            input_fingerprint=fingerprint,
            idempotency_key=None if recompute else idempotency_key,
            result=fit_card.model_dump(mode="json"),
        )
        if recompute:
            self._session.add(run)
            await self._session.flush()
            return MatchRunRead.from_run(run, is_stale=False)

        try:
            async with self._session.begin_nested():
                self._session.add(run)
                await self._session.flush()
        except IntegrityError:
            # A concurrent request may have inserted this key after our lookup. The unique
            # database index makes one request the winner; return its committed run instead.
            result = await self._session.execute(
                select(MatchRun).where(MatchRun.idempotency_key == idempotency_key).limit(1)
            )
            existing = result.scalar_one_or_none()
            if existing is None:
                raise
            return MatchRunRead.from_run(existing, is_stale=False)
        return MatchRunRead.from_run(run, is_stale=False)

    async def run_for_candidate(
        self, user_id: int, vacancy_id: int, *, recompute: bool = False
    ) -> MatchRunRead:
        """Compare the authenticated candidate's own profile with one open vacancy."""
        candidate = await get_own_candidate_match_data(self._session, user_id)
        if candidate is None:
            raise NotFoundError(_RESOURCE_NOT_FOUND)
        vacancy = await get_vacancy_match_data(self._session, vacancy_id, require_open=True)
        if vacancy is None:
            raise NotFoundError(_RESOURCE_NOT_FOUND)
        run = await self._run(candidate, vacancy, recompute=recompute)
        await self._session.commit()
        return run

    async def run_for_company(
        self,
        user_id: int,
        vacancy_id: int,
        candidate_id: int,
        *,
        recompute: bool = False,
    ) -> MatchRunRead:
        """Compare a discoverable candidate with an open vacancy owned by this company."""
        vacancy = await get_owned_open_vacancy_match_data(self._session, vacancy_id, user_id)
        if vacancy is None:
            raise NotFoundError(_RESOURCE_NOT_FOUND)
        candidate = await get_discoverable_candidate_match_data(self._session, candidate_id)
        if candidate is None:
            raise NotFoundError(_RESOURCE_NOT_FOUND)
        run = await self._run(candidate, vacancy, recompute=recompute)
        await self._session.commit()
        return run

    async def list_candidates_for_vacancy(
        self, user_id: int, vacancy_id: int, *, offset: int, limit: int
    ) -> Sequence[CandidateMatchRead]:
        """Return consented candidate projections with the fit cards for an owned vacancy."""
        vacancy = await get_owned_open_vacancy_match_data(self._session, vacancy_id, user_id)
        if vacancy is None:
            raise NotFoundError(_RESOURCE_NOT_FOUND)

        candidates = await list_discoverable_candidate_match_data(
            self._session, offset=offset, limit=limit
        )
        result = [
            CandidateMatchRead(
                candidate_id=candidate.candidate_id,
                profile=CandidateProjection.from_projection(candidate.projection or {}),
                match=await self._run(candidate, vacancy, recompute=False),
            )
            for candidate in candidates
        ]
        await self._session.commit()
        return tuple(result)

    async def list_vacancies_for_candidate(
        self, user_id: int, *, offset: int, limit: int
    ) -> Sequence[VacancyMatchRead]:
        """Return open vacancy cards and matching results for the caller's own profile."""
        candidate = await get_own_candidate_match_data(self._session, user_id)
        if candidate is None:
            raise NotFoundError(_RESOURCE_NOT_FOUND)
        vacancies = await list_open_vacancy_match_data(self._session, offset=offset, limit=limit)
        result = [
            VacancyMatchRead(
                vacancy=VacancyOpportunityRead.from_vacancy(vacancy),
                match=await self._run(candidate, vacancy, recompute=False),
            )
            for vacancy in vacancies
        ]
        await self._session.commit()
        return tuple(result)

    async def get_run_for_candidate(self, user_id: int, run_id: int) -> MatchRunRead:
        """Retrieve one historical run only for its candidate owner."""
        run = await self._get_run(run_id)
        candidate = await get_own_candidate_match_data(self._session, user_id)
        if candidate is None or candidate.candidate_id != run.candidate_id:
            raise NotFoundError(_RESOURCE_NOT_FOUND)
        vacancy = await get_vacancy_match_data(self._session, run.vacancy_id, require_open=False)
        return MatchRunRead.from_run(
            run,
            is_stale=vacancy is None or _fingerprint(candidate, vacancy) != run.input_fingerprint,
        )

    async def get_run_for_company(self, user_id: int, run_id: int) -> MatchRunRead:
        """Retrieve one historical run only while its vacancy and candidate stay visible."""
        run = await self._get_run(run_id)
        vacancy = await get_owned_vacancy_match_data(self._session, run.vacancy_id, user_id)
        candidate = await get_discoverable_candidate_match_data(self._session, run.candidate_id)
        if vacancy is None or candidate is None:
            raise NotFoundError(_RESOURCE_NOT_FOUND)
        return MatchRunRead.from_run(
            run,
            is_stale=_fingerprint(candidate, vacancy) != run.input_fingerprint,
        )

    async def _get_run(self, run_id: int) -> MatchRun:
        """Load a run or hide it as a not-found resource."""
        result = await self._session.execute(select(MatchRun).where(MatchRun.id == run_id))
        run = result.scalar_one_or_none()
        if run is None:
            raise NotFoundError(_RESOURCE_NOT_FOUND)
        return run

    async def build_candidate_next_steps(
        self,
        user_id: int,
        vacancy_id: int,
        step_count: int = DEFAULT_STEP_COUNT,
    ) -> NextStepsPlan:
        """Build a next-steps plan using only the authenticated candidate's data."""
        profile = await self._candidates.get_profile_by_user(user_id)
        if profile is None:
            raise CandidateProfileNotFoundError

        vacancy = await find_open_vacancy(self._session, vacancy_id)
        if vacancy is None:
            raise VacancyNotFoundError

        skills = await self._candidates.list_skills(profile.id)
        evidences = await self._candidates.list_evidences_for_candidate(profile.id)

        snapshot = CandidateSnapshot(
            candidate_id=profile.id,
            skills=tuple(skills),
            evidences=tuple(evidences),
            work_modes=tuple(profile.work_modes),
            contract_types=tuple(profile.contract_types),
            preferred_locations=tuple(profile.preferred_locations),
        )

        fit_card = build_fit_card(snapshot, vacancy)
        return build_next_steps_plan(fit_card, step_count)
