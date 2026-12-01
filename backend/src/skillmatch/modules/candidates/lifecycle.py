"""The destination of derived data that exists today: the candidates' own tables (FR-019).

SkillMatch has no external search or vector index yet (``modules/rag`` and ``modules/matching`` are
empty), so the only places that can hold data derived from a candidate are the database tables of
this module. This adapter is the real, verifiable destination for them:

* ``purge`` sweeps rows that outlived an erased profile (an interrupted or buggy deletion).
* ``verify`` *looks*: it counts what is left, or checks that the gate that exposes the data is
  closed. It never assumes success.

When an external index is added, it gets its own adapter registered next to this one. Until then no
guarantee about external indexes exists, and none is claimed.
"""

from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from skillmatch.modules.candidates.repository import CandidateRepository
from skillmatch.modules.lifecycle import JobKind, PurgeRequest, PurgeScope, Verification


class CandidateResidueAdapter:
    """Purges and verifies candidate data held in this application's own database."""

    name: Final = "candidate_data"

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        """Create the adapter; each call opens its own short session."""
        self._session_factory = session_factory

    async def purge(self, request: PurgeRequest) -> None:
        """Remove rows left behind by an erased profile.

        A consent withdrawal has nothing to purge here: the data is not materialised anywhere
        else, and the projection checks the live consent on every read.
        """
        if request.kind is not JobKind.PROFILE_ERASURE:
            return
        async with self._session_factory() as session:
            repository = CandidateRepository(session)
            if await repository.get_profile_by_id(request.candidate_id) is None:
                await repository.delete_candidate_dependents(request.candidate_id)
                await session.commit()

    async def verify(self, request: PurgeRequest) -> Verification:
        """Check by inspection that nothing the candidate withdrew is still reachable."""
        async with self._session_factory() as session:
            repository = CandidateRepository(session)
            profile = await repository.get_profile_by_id(request.candidate_id)
            if request.kind is JobKind.PROFILE_ERASURE:
                if profile is not None:
                    # The id belongs to a profile again (SQLite reuses ids); it is not ours.
                    return Verification.SUPERSEDED
                leftover = await repository.count_candidate_dependents(request.candidate_id)
                return Verification.ABSENT if leftover == 0 else Verification.STILL_PRESENT

            if profile is None:
                return Verification.ABSENT
            consents = {
                consent.purpose: consent.granted
                for consent in await repository.list_consents(profile.id)
            }
            if consents.get(request.scope.value, False):
                return Verification.SUPERSEDED  # granted again after the withdrawal
            if request.scope is PurgeScope.DISCOVERY and profile.discoverable:
                return Verification.STILL_PRESENT
            return Verification.ABSENT
