"""HTTP endpoints for the candidate interview flow (A-05)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from skillmatch.api.deps import require_roles
from skillmatch.api.problems import problem_responses
from skillmatch.modules.identity.models import User, UserRole
from skillmatch.modules.interview.schemas import (
    InterviewAnswersRequest,
    InterviewPreparedRead,
    InterviewRequest,
    InterviewResultRead,
    InterviewReviewRequest,
)
from skillmatch.modules.interview.service import InterviewService, InterviewServiceError

router = APIRouter(prefix="/interviews", tags=["interviews"])

TalentDep = Annotated[User, Depends(require_roles(UserRole.TALENTO))]


def get_interview_service() -> InterviewService:
    """Build the stateless interview service for one request."""
    return InterviewService()


InterviewServiceDep = Annotated[InterviewService, Depends(get_interview_service)]


@router.post(
    "/prepare",
    summary="Prepare interview questions for a candidate",
    responses=problem_responses(401, 403, 422, 429),
)
async def prepare_interview(
    body: InterviewRequest,
    _current_user: TalentDep,
    service: InterviewServiceDep,
) -> InterviewPreparedRead:
    """Prepare questions from the selected versioned role profile."""
    try:
        return service.prepare(body.role_id)
    except InterviewServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.post(
    "/feedback",
    summary="Generate interview feedback from candidate answers",
    responses=problem_responses(401, 403, 422, 429, 503),
)
async def generate_interview_feedback(
    body: InterviewAnswersRequest,
    _current_user: TalentDep,
    service: InterviewServiceDep,
) -> InterviewResultRead:
    """Generate an unreviewed feedback draft; no result is persisted."""
    try:
        return service.run(body.role_id, body.answers)
    except InterviewServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.post(
    "/review",
    summary="Review and explicitly approve interview feedback",
    responses=problem_responses(401, 403, 422, 429, 503),
)
async def review_interview_feedback(
    body: InterviewReviewRequest,
    _current_user: TalentDep,
    service: InterviewServiceDep,
) -> InterviewResultRead:
    """Record the candidate's explicit approval in the in-memory flow result."""
    try:
        return service.run(body.role_id, body.answers, approved=body.approved)
    except InterviewServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


__all__ = ["router"]
