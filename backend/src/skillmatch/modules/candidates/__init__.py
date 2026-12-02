"""Candidates: profiles, declared skills, preferences, projects and reviewed evidence."""

from skillmatch.modules.candidates.errors import CandidateProfileNotFoundError
from skillmatch.modules.candidates.models import CandidateProfile, ConsentPurpose
from skillmatch.modules.candidates.repository import CandidateRepository

__all__ = [
    "CandidateProfile",
    "CandidateProfileNotFoundError",
    "CandidateRepository",
    "ConsentPurpose",
]
