"""Persistence access of the interactions module.

The repository only reads and stages changes; the business rules (who may express interest, when a
match is created, when it is closed) belong to
:class:`skillmatch.modules.interactions.service.InteractionService`.

Every query that returns a party's data is scoped by the owner: a company sees only rows whose
``company_id`` is its own, a candidate only rows whose ``candidate_id`` is their own profile. The
service passes those ids from the authenticated user, never from the request body.
"""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.interactions.models import (
    Interest,
    InterestActor,
    InterestState,
    MatchState,
    MutualMatch,
)


class InteractionRepository:
    """Queries and staged changes for interests and matches."""

    def __init__(self, session: AsyncSession) -> None:
        """Bind the repository to the session of the current request."""
        self._session = session

    # ------------------------------------------------------------------ interests
    async def get_interest(
        self,
        company_id: int,
        candidate_id: int,
        vacancy_id: int,
        actor: InterestActor,
        *,
        for_update: bool = False,
    ) -> Interest | None:
        """Return the interest one actor declared about one candidate for one vacancy.

        ``for_update`` locks the row for the rest of the transaction. It is what serialises the
        two expressions of interest that create a match: the second one waits for the first to
        commit and then sees it.
        """
        statement = select(Interest).where(
            Interest.company_id == company_id,
            Interest.candidate_id == candidate_id,
            Interest.vacancy_id == vacancy_id,
            Interest.actor == actor.value,
        )
        if for_update:
            statement = statement.with_for_update()
        result = await self._session.execute(statement)
        return result.scalar_one_or_none()

    async def list_candidate_interests(
        self, candidate_id: int, vacancy_id: int | None = None
    ) -> Sequence[Interest]:
        """Return the interests the candidate themselves expressed, optionally for one vacancy.

        Filtering by ``candidate_id`` alone would return both sides of the conversation, because
        a company's interest also points at the candidate. The ``actor`` is what keeps the two
        apart: until the interest is mutual, the candidate must not see that a company is
        interested (US-09).
        """
        statement = (
            select(Interest)
            .where(
                Interest.candidate_id == candidate_id,
                Interest.actor == InterestActor.CANDIDATE.value,
            )
            .order_by(Interest.id)
        )
        if vacancy_id is not None:
            statement = statement.where(Interest.vacancy_id == vacancy_id)
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def list_company_interests(
        self, company_id: int, *, vacancy_id: int | None = None
    ) -> Sequence[Interest]:
        """Return the interests the company itself expressed, optionally for one vacancy."""
        statement = (
            select(Interest)
            .where(
                Interest.company_id == company_id,
                Interest.actor == InterestActor.COMPANY.value,
            )
            .order_by(Interest.id)
        )
        if vacancy_id is not None:
            statement = statement.where(Interest.vacancy_id == vacancy_id)
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def list_company_interests_for_candidate(self, candidate_id: int) -> Sequence[Interest]:
        """Return active company signals addressed to this candidate, without company identity."""
        result = await self._session.execute(
            select(Interest)
            .where(
                Interest.candidate_id == candidate_id,
                Interest.actor == InterestActor.COMPANY.value,
                Interest.state == InterestState.ACTIVE.value,
            )
            .order_by(Interest.created_at.desc(), Interest.id.desc())
        )
        return list(result.scalars().all())

    async def list_candidate_interests_for_company(
        self,
        company_id: int,
        *,
        vacancy_id: int | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> Sequence[Interest]:
        """List active candidate-initiated interests for this company's vacancies."""
        statement = select(Interest).where(
            Interest.company_id == company_id,
            Interest.actor == InterestActor.CANDIDATE.value,
            Interest.state == InterestState.ACTIVE.value,
        )
        if vacancy_id is not None:
            statement = statement.where(Interest.vacancy_id == vacancy_id)
        statement = statement.order_by(Interest.created_at.desc(), Interest.id.desc())
        statement = statement.offset(offset).limit(limit)
        result = await self._session.execute(statement)
        return list(result.scalars().all())

    async def list_active_interests(
        self, candidate_id: int, vacancy_id: int, actor: InterestActor
    ) -> Sequence[Interest]:
        """Return the active interests of one actor for a candidate and vacancy."""
        result = await self._session.execute(
            select(Interest)
            .where(
                Interest.candidate_id == candidate_id,
                Interest.vacancy_id == vacancy_id,
                Interest.actor == actor.value,
                Interest.state == InterestState.ACTIVE.value,
            )
            .order_by(Interest.id)
        )
        return list(result.scalars().all())

    def add_interest(self, interest: Interest) -> None:
        """Stage a new interest."""
        self._session.add(interest)

    # ------------------------------------------------------------------ matches
    async def get_match(
        self, candidate_id: int, vacancy_id: int, *, for_update: bool = False
    ) -> MutualMatch | None:
        """Return the match of one candidate and one vacancy, at most one by construction."""
        statement = select(MutualMatch).where(
            MutualMatch.candidate_id == candidate_id,
            MutualMatch.vacancy_id == vacancy_id,
        )
        if for_update:
            statement = statement.with_for_update()
        result = await self._session.execute(statement)
        return result.scalar_one_or_none()

    async def list_matches_for_candidate(self, candidate_id: int) -> Sequence[MutualMatch]:
        """Return every match of a candidate, oldest first."""
        result = await self._session.execute(
            select(MutualMatch)
            .where(MutualMatch.candidate_id == candidate_id)
            .order_by(MutualMatch.id)
        )
        return list(result.scalars().all())

    async def list_matches_for_company(self, company_id: int) -> Sequence[MutualMatch]:
        """Return every match of a company, oldest first."""
        result = await self._session.execute(
            select(MutualMatch).where(MutualMatch.company_id == company_id).order_by(MutualMatch.id)
        )
        return list(result.scalars().all())

    def add_match(self, match: MutualMatch) -> None:
        """Stage a new match."""
        self._session.add(match)

    async def active_match_count(self, candidate_id: int) -> int:
        """Count the active matches of a candidate: the gate the residue check inspects."""
        result = await self._session.execute(
            select(MutualMatch.id).where(
                MutualMatch.candidate_id == candidate_id,
                MutualMatch.state == MatchState.ACTIVE.value,
            )
        )
        return len(result.scalars().all())
