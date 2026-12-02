"""Jobs: vacancies with essential, desirable and objective requirements.

Other modules read a vacancy through :class:`VacancyRepository` and :class:`VacancyView`; the
tables and the status vocabulary stay private to this module.
"""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.jobs.matching import (
    VacancyMatchData,
    get_owned_open_vacancy_match_data,
    get_owned_vacancy_match_data,
    get_vacancy_match_data,
    list_open_vacancy_match_data,
)
from skillmatch.modules.jobs.repository import VacancyRepository


@dataclass(frozen=True, slots=True)
class VacancyView:
    """What another module may know about a vacancy: who owns it and whether it is open."""

    id: int
    company_id: int


async def find_open_vacancy(session: AsyncSession, vacancy_id: int) -> VacancyView | None:
    """Return an open vacancy, or ``None`` when it does not exist or is closed."""
    vacancy = await VacancyRepository(session).get_by_id(vacancy_id)
    if vacancy is None or vacancy.status != "open":
        return None
    return VacancyView(id=vacancy.id, company_id=vacancy.company_id)


async def find_own_open_vacancy(
    session: AsyncSession, vacancy_id: int, company_id: int
) -> VacancyView | None:
    """Return the company's own open vacancy, or ``None`` when it is not one of its open ones."""
    vacancy = await VacancyRepository(session).get_open_for_company(vacancy_id, company_id)
    return None if vacancy is None else VacancyView(id=vacancy.id, company_id=vacancy.company_id)


__all__ = [
    "VacancyMatchData",
    "VacancyView",
    "find_open_vacancy",
    "find_own_open_vacancy",
    "get_owned_open_vacancy_match_data",
    "get_owned_vacancy_match_data",
    "get_vacancy_match_data",
    "list_open_vacancy_match_data",
]
