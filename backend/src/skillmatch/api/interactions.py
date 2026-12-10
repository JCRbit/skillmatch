"""HTTP endpoints of the interest and mutual match flow (B-07).

===============================================  =======  ==========================================
Endpoint                                         Access   Purpose
===============================================  =======  ==========================================
``POST   /companies/me/interests``               company  Express interest in a shared profile.
``DELETE /companies/me/interests``               company  Withdraw that interest.
``GET    /companies/me/interests``               company  List the company's own interests.
``GET    /companies/me/matches``                 company  List the company's matches.
``GET    /companies/me/matches/{match_id}``      company  Read one match and its contact.
``POST   /candidates/me/interests``              talent   Express interest in an open vacancy.
``DELETE /candidates/me/interests/{vacancy_id}`` talent   Withdraw that interest.
``GET    /candidates/me/interests``              talent   List the candidate's own interests.
``GET    /candidates/me/matches``                talent   List the candidate's matches.
``GET    /candidates/me/matches/{match_id}``     talent   Read one match and its contact.
``POST   /candidates/me/matches/{match_id}/release-contact`` talent  Authorize contact sharing.
===============================================  =======  ==========================================

Neither side can name itself: the company is always the caller's company and the candidate is
always the caller's profile, both resolved from the verified token. The only identifiers a client
sends are business identifiers (a vacancy, a pseudonymised profile it already read, a match), and
every one of them is scoped to the caller before use, so another party's row answers ``404``
exactly like one that does not exist.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from skillmatch.api.deps import SessionDep, require_roles
from skillmatch.api.problems import problem_responses
from skillmatch.modules.identity.models import User, UserRole
from skillmatch.modules.interactions.schemas import (
    CandidateIncomingInterestRead,
    CandidateInterestCreate,
    CompanyCandidateInterestRead,
    CompanyInterestCreate,
    InterestRead,
    InterestResponse,
    MatchRead,
)
from skillmatch.modules.interactions.service import InteractionService, MatchView

router = APIRouter(tags=["interactions"])

TalentDep = Annotated[User, Depends(require_roles(UserRole.TALENTO))]
CompanyUserDep = Annotated[User, Depends(require_roles(UserRole.EMPRESA))]

_MAX_DB_INTEGER = 2_147_483_647
VacancyIdPath = Annotated[int, Path(ge=1, le=_MAX_DB_INTEGER, description="Id of a vacancy.")]
MatchIdPath = Annotated[int, Path(ge=1, le=_MAX_DB_INTEGER, description="Id of a match.")]
VacancyIdQuery = Annotated[int, Query(ge=1, le=_MAX_DB_INTEGER, description="Id of a vacancy.")]
CandidateIdQuery = Annotated[
    int, Query(ge=1, le=_MAX_DB_INTEGER, description="Id of a pseudonymised candidate profile.")
]


def get_interaction_service(session: SessionDep) -> InteractionService:
    """Build the :class:`InteractionService` for one request."""
    return InteractionService(session)


InteractionServiceDep = Annotated[InteractionService, Depends(get_interaction_service)]
"""The interactions service of the current request."""


# --------------------------------------------------------------------------- company side
@router.post(
    "/companies/me/interests",
    status_code=status.HTTP_201_CREATED,
    summary="Express interest in a candidate profile",
    responses=problem_responses(401, 403, 404, 409, 422, 429),
)
async def express_company_interest(
    body: CompanyInterestCreate,
    current_user: CompanyUserDep,
    service: InteractionServiceDep,
) -> InterestResponse:
    """Record the company's interest in a pseudonymised profile for one of its vacancies.

    The response carries ``match`` only when the candidate had already expressed interest in that
    vacancy: the match, and the contact it releases, are computed by the server.
    """
    result = await service.express_company_interest(current_user.id, body)
    return InterestResponse(interest=result.interest, match=result.match)


@router.delete(
    "/companies/me/interests",
    summary="Withdraw an interest",
    responses=problem_responses(401, 403, 404, 409, 422, 429),
)
async def withdraw_company_interest(
    vacancy_id: VacancyIdQuery,
    candidate_id: CandidateIdQuery,
    current_user: CompanyUserDep,
    service: InteractionServiceDep,
) -> InterestResponse:
    """Withdraw the company's interest; the match, if any, is closed in the same transaction."""
    result = await service.withdraw_company_interest(current_user.id, vacancy_id, candidate_id)
    return InterestResponse(interest=result.interest, match=result.match)


@router.get(
    "/companies/me/interests",
    summary="List my company's interests",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def list_company_interests(
    current_user: CompanyUserDep,
    service: InteractionServiceDep,
    vacancy_id: Annotated[int | None, Query(ge=1, le=_MAX_DB_INTEGER)] = None,
) -> list[InterestRead]:
    """Return the interests the caller's company expressed, optionally for one vacancy."""
    interests = await service.list_company_interests(current_user.id, vacancy_id=vacancy_id)
    return [InterestRead.from_interest(interest) for interest in interests]


@router.get(
    "/companies/me/candidate-interests",
    summary="List active candidate interests in my vacancies",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def list_candidate_interests_for_company(
    current_user: CompanyUserDep,
    service: InteractionServiceDep,
    vacancy_id: Annotated[int | None, Query(ge=1, le=_MAX_DB_INTEGER)] = None,
    offset: Annotated[int, Query(ge=0, le=_MAX_DB_INTEGER)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[CompanyCandidateInterestRead]:
    """Return consented pseudonymised candidate interests in the caller's vacancies."""
    views = await service.list_candidate_interests_for_company(
        current_user.id, vacancy_id=vacancy_id, offset=offset, limit=limit
    )
    return [
        CompanyCandidateInterestRead.from_interest(view.interest, profile=view.profile)
        for view in views
    ]


@router.get(
    "/companies/me/matches",
    summary="List my company's matches",
    responses=problem_responses(401, 403, 404, 429),
)
async def list_company_matches(
    current_user: CompanyUserDep, service: InteractionServiceDep
) -> list[MatchRead]:
    """Return the company's matches, with the candidate's contact only while released."""
    views: list[MatchView] = await service.list_company_matches(current_user.id)
    return [MatchRead.from_match(view.match, view.contact) for view in views]


@router.get(
    "/companies/me/matches/{match_id}",
    summary="Read one of my company's matches",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def read_company_match(
    match_id: MatchIdPath, current_user: CompanyUserDep, service: InteractionServiceDep
) -> MatchRead:
    """Return one match of the caller's company, or ``404`` if it is not theirs."""
    view = await service.read_company_match(current_user.id, match_id)
    return MatchRead.from_match(view.match, view.contact)


# --------------------------------------------------------------------------- candidate side
@router.post(
    "/candidates/me/interests",
    status_code=status.HTTP_201_CREATED,
    summary="Express interest in a vacancy",
    responses=problem_responses(401, 403, 404, 409, 422, 429),
)
async def express_candidate_interest(
    body: CandidateInterestCreate,
    current_user: TalentDep,
    service: InteractionServiceDep,
) -> InterestResponse:
    """Record the candidate's interest in an open vacancy; the match is computed by the server."""
    result = await service.express_candidate_interest(current_user.id, body)
    return InterestResponse(interest=result.interest, match=result.match)


@router.delete(
    "/candidates/me/interests/{vacancy_id}",
    summary="Withdraw an interest",
    responses=problem_responses(401, 403, 404, 409, 422, 429),
)
async def withdraw_candidate_interest(
    vacancy_id: VacancyIdPath, current_user: TalentDep, service: InteractionServiceDep
) -> InterestResponse:
    """Withdraw the candidate's interest; the match, if any, is closed in the same transaction."""
    result = await service.withdraw_candidate_interest(current_user.id, vacancy_id)
    return InterestResponse(interest=result.interest, match=result.match)


@router.get(
    "/candidates/me/interests",
    summary="List my interests",
    responses=problem_responses(401, 403, 404, 429),
)
async def list_candidate_interests(
    current_user: TalentDep, service: InteractionServiceDep
) -> list[InterestRead]:
    """Return the interests the caller expressed, oldest first."""
    interests = await service.list_candidate_interests(current_user.id)
    return [InterestRead.from_interest(interest) for interest in interests]


@router.get(
    "/candidates/me/company-interests",
    summary="List active company interest signals for me",
    responses=problem_responses(401, 403, 404, 429),
)
async def list_candidate_company_interests(
    current_user: TalentDep, service: InteractionServiceDep
) -> list[CandidateIncomingInterestRead]:
    """Return employer signals without exposing company identity or contact details."""
    return await service.list_candidate_company_interests(current_user.id)


@router.get(
    "/candidates/me/matches",
    summary="List my matches",
    responses=problem_responses(401, 403, 404, 429),
)
async def list_candidate_matches(
    current_user: TalentDep, service: InteractionServiceDep
) -> list[MatchRead]:
    """Return the caller's matches, with the company's contact only while released."""
    views: list[MatchView] = await service.list_candidate_matches(current_user.id)
    return [MatchRead.from_match(view.match, view.contact) for view in views]


@router.get(
    "/candidates/me/matches/{match_id}",
    summary="Read one of my matches",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def read_candidate_match(
    match_id: MatchIdPath, current_user: TalentDep, service: InteractionServiceDep
) -> MatchRead:
    """Return one of the caller's matches, or ``404`` if it is not theirs."""
    view = await service.read_candidate_match(current_user.id, match_id)
    return MatchRead.from_match(view.match, view.contact)


@router.post(
    "/candidates/me/matches/{match_id}/release-contact",
    summary="Release contact for one mutual match",
    responses=problem_responses(401, 403, 404, 422, 429),
)
async def release_candidate_match_contact(
    match_id: MatchIdPath, current_user: TalentDep, service: InteractionServiceDep
) -> MatchRead:
    """Release contact only after the matched candidate explicitly opts in."""
    view = await service.release_candidate_match_contact(current_user.id, match_id)
    return MatchRead.from_match(view.match, view.contact)
