"""Bounded vacancy views used by matching and opportunity discovery."""

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.companies import Company
from skillmatch.modules.jobs.models import Vacancy, VacancyStatus


@dataclass(slots=True)
class VacancyMatchData:
    """Vacancy fields used by M-01 and the candidate-facing opportunity card."""

    id: int
    company_id: int
    title: str
    description: str
    seniority: str
    location: str | None
    work_mode: str
    contract_type: str
    salary_min: int | None
    salary_max: int | None
    salary_currency: str | None
    essential_skills: list[str]
    desirable_skills: list[str]
    status: str


def _match_data(vacancy: Vacancy) -> VacancyMatchData:
    """Copy the fields needed for matching without leaking the ORM object across modules."""
    return VacancyMatchData(
        id=vacancy.id,
        company_id=vacancy.company_id,
        title=vacancy.title,
        description=vacancy.description,
        seniority=vacancy.seniority,
        location=vacancy.location,
        work_mode=vacancy.work_mode,
        contract_type=vacancy.contract_type,
        salary_min=vacancy.salary_min,
        salary_max=vacancy.salary_max,
        salary_currency=vacancy.salary_currency,
        essential_skills=list(vacancy.essential_skills),
        desirable_skills=list(vacancy.desirable_skills),
        status=vacancy.status,
    )


async def get_vacancy_match_data(
    session: AsyncSession, vacancy_id: int, *, require_open: bool
) -> VacancyMatchData | None:
    """Load a vacancy by id, optionally requiring its published/open state."""
    statement = select(Vacancy).where(Vacancy.id == vacancy_id)
    if require_open:
        statement = statement.where(Vacancy.status == VacancyStatus.OPEN.value)
    result = await session.execute(statement)
    vacancy = result.scalar_one_or_none()
    return None if vacancy is None else _match_data(vacancy)


async def get_owned_open_vacancy_match_data(
    session: AsyncSession, vacancy_id: int, user_id: int
) -> VacancyMatchData | None:
    """Load an open vacancy only when it belongs to the authenticated company user."""
    result = await session.execute(
        select(Vacancy)
        .join(Company, Company.id == Vacancy.company_id)
        .where(
            Vacancy.id == vacancy_id,
            Company.user_id == user_id,
            Vacancy.status == VacancyStatus.OPEN.value,
        )
    )
    vacancy = result.scalar_one_or_none()
    return None if vacancy is None else _match_data(vacancy)


async def get_owned_vacancy_match_data(
    session: AsyncSession, vacancy_id: int, user_id: int
) -> VacancyMatchData | None:
    """Load a vacancy of this company regardless of status for historical result checks."""
    result = await session.execute(
        select(Vacancy)
        .join(Company, Company.id == Vacancy.company_id)
        .where(Vacancy.id == vacancy_id, Company.user_id == user_id)
    )
    vacancy = result.scalar_one_or_none()
    return None if vacancy is None else _match_data(vacancy)


async def list_open_vacancy_match_data(
    session: AsyncSession, *, offset: int, limit: int
) -> Sequence[VacancyMatchData]:
    """Return a stable, bounded page of open vacancies with no company-private fields."""
    result = await session.execute(
        select(Vacancy)
        .where(Vacancy.status == VacancyStatus.OPEN.value)
        .order_by(Vacancy.id)
        .offset(offset)
        .limit(limit)
    )
    return tuple(_match_data(vacancy) for vacancy in result.scalars().all())
