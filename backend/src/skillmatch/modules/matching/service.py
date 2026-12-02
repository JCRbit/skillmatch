"""Application service for candidate-vacancy matching and next steps."""

from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.candidates import (
    CandidateProfileNotFoundError,
    CandidateRepository,
)
from skillmatch.modules.jobs import VacancyNotFoundError, find_open_vacancy
from skillmatch.modules.matching.engine import CandidateSnapshot, build_fit_card
from skillmatch.modules.matching.next_steps import (
    DEFAULT_STEP_COUNT,
    NextStepsPlan,
    build_next_steps_plan,
)


class MatchingService:
    """Build candidate-specific matching results for published vacancies."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._candidates = CandidateRepository(session)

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
