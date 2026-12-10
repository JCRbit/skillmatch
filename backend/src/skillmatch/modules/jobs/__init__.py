"""Public API for vacancies and their matching-related read view."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.jobs.errors import VacancyNotFoundError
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
    """Read-only vacancy data exposed to other modules."""

    id: int
    company_id: int
    seniority: str
    location: str | None
    work_mode: str
    contract_type: str
    salary_min: int | None
    salary_max: int | None
    essential_skills: list[str]
    desirable_skills: list[str]


async def find_open_vacancy(session: AsyncSession, vacancy_id: int) -> VacancyView | None:
    """Return an open vacancy view, or ``None`` when it does not exist or is closed."""
    vacancy = await VacancyRepository(session).get_by_id(vacancy_id)
    if vacancy is None or vacancy.status != "open":
        return None

    return VacancyView(
        id=vacancy.id,
        company_id=vacancy.company_id,
        seniority=vacancy.seniority,
        location=vacancy.location,
        work_mode=vacancy.work_mode,
        contract_type=vacancy.contract_type,
        salary_min=vacancy.salary_min,
        salary_max=vacancy.salary_max,
        essential_skills=vacancy.essential_skills,
        desirable_skills=vacancy.desirable_skills,
    )


async def find_vacancy_title(session: AsyncSession, vacancy_id: int) -> str | None:
    """Return a vacancy's public title without exposing its owning company."""
    vacancy = await VacancyRepository(session).get_by_id(vacancy_id)
    return vacancy.title if vacancy is not None else None


async def find_own_open_vacancy(
    session: AsyncSession, vacancy_id: int, company_id: int
) -> VacancyView | None:
    """Return the company's own open vacancy, or ``None`` when it is not one of its open ones."""
    vacancy = await VacancyRepository(session).get_open_for_company(vacancy_id, company_id)
    if vacancy is None:
        return None

    return VacancyView(
        id=vacancy.id,
        company_id=vacancy.company_id,
        seniority=vacancy.seniority,
        location=vacancy.location,
        work_mode=vacancy.work_mode,
        contract_type=vacancy.contract_type,
        salary_min=vacancy.salary_min,
        salary_max=vacancy.salary_max,
        essential_skills=vacancy.essential_skills,
        desirable_skills=vacancy.desirable_skills,
    )


__all__ = [
    "VacancyMatchData",
    "VacancyNotFoundError",
    "VacancyView",
    "find_open_vacancy",
    "find_own_open_vacancy",
    "find_vacancy_title",
    "get_owned_open_vacancy_match_data",
    "get_owned_vacancy_match_data",
    "get_vacancy_match_data",
    "list_open_vacancy_match_data",
]
