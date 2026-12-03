"""Matching endpoints for company discovery and a candidate's own opportunities."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from skillmatch.api.deps import CurrentUserDep, SessionDep, require_roles
from skillmatch.api.problems import problem_responses
from skillmatch.core.errors import PermissionDeniedError
from skillmatch.modules.identity.models import User, UserRole
from skillmatch.modules.matching.schemas import (
    CandidateMatchRead,
    MatchRunRead,
    VacancyMatchRead,
)
from skillmatch.modules.matching.service import MatchingService

router = APIRouter(prefix="/matches", tags=["matching"])

_MAX_DB_INTEGER = 2_147_483_647
_MAX_PAGE_SIZE = 100
VacancyIdPath = Annotated[int, Path(ge=1, le=_MAX_DB_INTEGER)]
CandidateIdPath = Annotated[int, Path(ge=1, le=_MAX_DB_INTEGER)]
MatchRunIdPath = Annotated[int, Path(ge=1, le=_MAX_DB_INTEGER)]
CompanyDep = Annotated[User, Depends(require_roles(UserRole.EMPRESA))]
TalentDep = Annotated[User, Depends(require_roles(UserRole.TALENTO))]


def get_matching_service(session: SessionDep) -> MatchingService:
    """Build the M-02 application service for one request."""
    return MatchingService(session)


MatchingServiceDep = Annotated[MatchingService, Depends(get_matching_service)]


@router.get(
    "/vacancies/{vacancy_id}/candidates",
    summary="List consented candidates and their fit cards for my vacancy",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def list_candidates_for_vacancy(
    vacancy_id: VacancyIdPath,
    current_user: CompanyDep,
    service: MatchingServiceDep,
    offset: Annotated[int, Query(ge=0, le=_MAX_DB_INTEGER)] = 0,
    limit: Annotated[int, Query(ge=1, le=_MAX_PAGE_SIZE)] = 20,
) -> list[CandidateMatchRead]:
    """List only pseudonymised profiles that currently allow discovery."""
    candidates = await service.list_candidates_for_vacancy(
        current_user.id, vacancy_id, offset=offset, limit=limit
    )
    return list(candidates)


@router.get(
    "/me/vacancies",
    summary="List open vacancies and fit cards for my profile",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def list_vacancies_for_candidate(
    current_user: TalentDep,
    service: MatchingServiceDep,
    offset: Annotated[int, Query(ge=0, le=_MAX_DB_INTEGER)] = 0,
    limit: Annotated[int, Query(ge=1, le=_MAX_PAGE_SIZE)] = 20,
) -> list[VacancyMatchRead]:
    """List open opportunities using only the authenticated candidate's own profile."""
    vacancies = await service.list_vacancies_for_candidate(
        current_user.id, offset=offset, limit=limit
    )
    return list(vacancies)


@router.post(
    "/me/vacancies/{vacancy_id}/run",
    summary="Calculate my fit card for one open vacancy",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def run_for_candidate(
    vacancy_id: VacancyIdPath,
    current_user: TalentDep,
    service: MatchingServiceDep,
    recompute: Annotated[
        bool, Query(description="Append a new run even when inputs are unchanged.")
    ] = False,
) -> MatchRunRead:
    """Calculate an auditable fit card for the caller's own profile."""
    return await service.run_for_candidate(current_user.id, vacancy_id, recompute=recompute)


@router.post(
    "/vacancies/{vacancy_id}/candidates/{candidate_id}/run",
    summary="Calculate a fit card for a candidate and my vacancy",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def run_for_company(
    vacancy_id: VacancyIdPath,
    candidate_id: CandidateIdPath,
    current_user: CompanyDep,
    service: MatchingServiceDep,
    recompute: Annotated[
        bool, Query(description="Append a new run even when inputs are unchanged.")
    ] = False,
) -> MatchRunRead:
    """Calculate an auditable fit card only for a discoverable candidate and owned vacancy."""
    return await service.run_for_company(
        current_user.id,
        vacancy_id,
        candidate_id,
        recompute=recompute,
    )


@router.get(
    "/runs/{run_id}",
    summary="Read an authorized match run and its freshness",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def read_run(
    run_id: MatchRunIdPath,
    current_user: CurrentUserDep,
    service: MatchingServiceDep,
) -> MatchRunRead:
    """Return a stored snapshot only to its candidate owner or the vacancy-owning company."""
    if current_user.role == UserRole.TALENTO:
        return await service.get_run_for_candidate(current_user.id, run_id)
    if current_user.role == UserRole.EMPRESA:
        return await service.get_run_for_company(current_user.id, run_id)
    raise PermissionDeniedError("No tienes permiso para acceder a este recurso.")
