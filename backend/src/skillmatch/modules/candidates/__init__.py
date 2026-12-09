"""Candidates: profiles, declared skills, preferences, projects and reviewed evidence."""

from skillmatch.modules.candidates.errors import CandidateProfileNotFoundError
from skillmatch.modules.candidates.matching import (
    CandidateEvidenceMatchData,
    CandidateMatchData,
    CandidateSkillMatchData,
    get_discoverable_candidate_match_data,
    get_own_candidate_match_data,
    list_discoverable_candidate_match_data,
)
from skillmatch.modules.candidates.models import CandidateProfile, ConsentPurpose
from skillmatch.modules.candidates.repository import CandidateRepository
from skillmatch.modules.candidates.schemas import CandidateProjection
from skillmatch.modules.candidates.service import CandidateService

__all__ = [
    "CandidateEvidenceMatchData",
    "CandidateMatchData",
    "CandidateProfile",
    "CandidateProfileNotFoundError",
    "CandidateProjection",
    "CandidateRepository",
    "CandidateService",
    "CandidateSkillMatchData",
    "ConsentPurpose",
    "get_discoverable_candidate_match_data",
    "get_own_candidate_match_data",
    "list_discoverable_candidate_match_data",
]
