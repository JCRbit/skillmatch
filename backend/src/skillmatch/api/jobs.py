"""Vacancy endpoints for company users."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, status

from skillmatch.api.deps import SessionDep, require_roles, verify_resource_ownership
from skillmatch.api.problems import problem_responses
from skillmatch.core.errors import NotFoundError
from skillmatch.modules.identity.models import User, UserRole
from skillmatch.modules.jobs import get_vacancy_match_data
from skillmatch.modules.jobs.schemas import VacancyCreate, VacancyRead, VacancyUpdate
from skillmatch.modules.jobs.service import VacancyService
from skillmatch.modules.rag.schemas import RagAnswerRead, RagQuestion
from skillmatch.modules.rag.vacancy import answer_vacancy_question

router = APIRouter(prefix="/jobs", tags=["jobs"])
CompanyUserDep = Annotated[User, Depends(require_roles(UserRole.EMPRESA))]
CandidateUserDep = Annotated[User, Depends(require_roles(UserRole.TALENTO))]
JobViewerDep = Annotated[User, Depends(require_roles(UserRole.EMPRESA, UserRole.TALENTO))]
_MAX_DB_INTEGER = 2_147_483_647
VacancyIdPath = Annotated[int, Path(ge=1, le=_MAX_DB_INTEGER, description="Id of a vacancy.")]


def get_vacancy_service(session: SessionDep) -> VacancyService:
    """Build vacancy service for request."""
    return VacancyService(session)


VacancyServiceDep = Annotated[VacancyService, Depends(get_vacancy_service)]


@router.get(
    "",
    summary="List vacancies for the authenticated user",
    responses=problem_responses(401, 403, 404, 429),
)
async def list_vacancies(
    current_user: JobViewerDep, service: VacancyServiceDep
) -> list[VacancyRead]:
    """List vacancies visible to the current role.

    Company users receive their own vacancies. Candidates receive open vacancies for discovery.
    """
    if current_user.role == UserRole.EMPRESA:
        vacancies = await service.list_mine(current_user.id)
    else:
        vacancies = await service.list_open()
    return [VacancyRead.from_vacancy(v) for v in vacancies]


@router.get(
    "/open",
    summary="List open vacancies for candidates",
    responses=problem_responses(401, 403, 429),
)
async def list_open_vacancies(
    _current_user: CandidateUserDep, service: VacancyServiceDep
) -> list[VacancyRead]:
    """List published vacancies without exposing drafts or closed offers."""
    vacancies = await service.list_open()
    return [VacancyRead.from_vacancy(vacancy) for vacancy in vacancies]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a vacancy",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def create_vacancy(
    body: VacancyCreate, current_user: CompanyUserDep, service: VacancyServiceDep
) -> VacancyRead:
    """Create a vacancy for authenticated company."""
    vacancy = await service.create(current_user.id, body)
    return VacancyRead.from_vacancy(vacancy)


@router.get(
    "/{vacancy_id}",
    summary="Read one of my vacancies",
    responses=problem_responses(401, 403, 404, 429),
)
async def read_vacancy(
    vacancy_id: VacancyIdPath, current_user: CompanyUserDep, service: VacancyServiceDep
) -> VacancyRead:
    """Read an owned vacancy."""
    owner_id = await service.get_owner_user_id(vacancy_id)
    verify_resource_ownership(owner_id, current_user, hide_if_unauthorized=True)
    vacancy = await service.get(vacancy_id, current_user.id)
    return VacancyRead.from_vacancy(vacancy)


@router.post(
    "/{vacancy_id}/chat",
    summary="Ask a grounded question about an open vacancy",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def chat_about_vacancy(
    vacancy_id: VacancyIdPath,
    body: RagQuestion,
    _current_user: CandidateUserDep,
    session: SessionDep,
) -> RagAnswerRead:
    """Answer a candidate's question using only the selected open vacancy."""
    vacancy = await get_vacancy_match_data(session, vacancy_id, require_open=True)
    if vacancy is None:
        raise NotFoundError("Recurso no encontrado.")
    return RagAnswerRead.from_answer(answer_vacancy_question(vacancy, body.question))


@router.patch(
    "/{vacancy_id}",
    summary="Update one of my vacancies",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def update_vacancy(
    vacancy_id: VacancyIdPath,
    body: VacancyUpdate,
    current_user: CompanyUserDep,
    service: VacancyServiceDep,
) -> VacancyRead:
    """Update an owned vacancy."""
    owner_id = await service.get_owner_user_id(vacancy_id)
    verify_resource_ownership(owner_id, current_user, hide_if_unauthorized=True)
    vacancy = await service.update(vacancy_id, current_user.id, body)
    return VacancyRead.from_vacancy(vacancy)


@router.delete(
    "/{vacancy_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete one of my vacancies",
    responses=problem_responses(401, 403, 404, 429),
)
async def delete_vacancy(
    vacancy_id: VacancyIdPath, current_user: CompanyUserDep, service: VacancyServiceDep
) -> None:
    """Delete an owned vacancy."""
    owner_id = await service.get_owner_user_id(vacancy_id)
    verify_resource_ownership(owner_id, current_user, hide_if_unauthorized=True)
    await service.delete(vacancy_id, current_user.id)
