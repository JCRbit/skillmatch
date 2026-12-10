"""Interactions: expressed interest, mutual match and consented contact release (B-07).

The rule of the module is one sentence: **one interest is visible as a pseudonymised signal, two
interests create a match exactly once, and only the two parties of a released match see contact**
(US-09, US-16, US-17, FR-011, FR-013).

Public API
----------
``InterestState`` / ``MatchState``
    The vocabularies of the two tables.
``InteractionService``
    Express and withdraw interest as either party; read the caller's own interests and matches.
``InterestResponse`` / ``MatchRead``
    What the API returns: the caller's own interest and, when there is one, the match with the
    contact of the other party only while it is released.

Why the contact is read here and not by the caller
--------------------------------------------------
The email lives in ``users``, which belongs to the identity module: this module asks it for
:class:`skillmatch.modules.identity.AccountContact`, which carries the email and nothing else, and
only when the match is released. The display name comes from the candidate profile. Nothing else of
the account is read, so a later change to the identity record cannot widen what a match reveals.
"""

from skillmatch.modules.interactions.errors import (
    InteractionNotFoundError,
    InterestNotAllowedError,
    VacancyNotOpenError,
)
from skillmatch.modules.interactions.models import (
    Interest,
    InterestActor,
    InterestState,
    MatchState,
    MutualMatch,
)
from skillmatch.modules.interactions.schemas import (
    CandidateInterestCreate,
    CompanyInterestCreate,
    ContactRead,
    InterestOutcome,
    InterestRead,
    InterestResponse,
    MatchRead,
)
from skillmatch.modules.interactions.service import InteractionService, MatchView

__all__ = [
    "CandidateInterestCreate",
    "CompanyInterestCreate",
    "ContactRead",
    "InteractionNotFoundError",
    "InteractionService",
    "Interest",
    "InterestActor",
    "InterestNotAllowedError",
    "InterestOutcome",
    "InterestRead",
    "InterestResponse",
    "InterestState",
    "MatchRead",
    "MatchState",
    "MatchView",
    "MutualMatch",
    "VacancyNotOpenError",
]
