"""HTTP endpoints for candidate profile assistance (A-07)."""

from fastapi import APIRouter

from skillmatch.api.candidates import CandidateServiceDep, TalentDep
from skillmatch.api.problems import problem_responses
from skillmatch.modules.agent_assist.schemas import ProfileAssistanceRead
from skillmatch.modules.agent_assist.service import ProfileAssistanceService

router = APIRouter(prefix="/agent-assist", tags=["agent-assist"])


@router.post(
    "/profile-assistance",
    summary="Generate editable profile suggestions and a cover letter draft",
    responses=problem_responses(401, 403, 404),
)
async def generate_profile_assistance(
    current_user: TalentDep,
    candidate_service: CandidateServiceDep,
) -> ProfileAssistanceRead:
    """Generate an editable draft using only the authenticated candidate's data."""
    service = ProfileAssistanceService()
    return await service.generate(candidate_service, current_user.id)


__all__ = ["router"]
