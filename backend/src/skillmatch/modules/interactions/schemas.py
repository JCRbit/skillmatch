"""Request and response models of the interaction endpoints (US-09, US-16, US-17).

Two rules shape these models:

* **No identity, no contact.** A response names a vacancy, a state and, when a match exists, the
  contact fields that a *released* match may include. Nothing a client typed is echoed back.
* **No free text.** There is no message field: expressing interest is a decision, not a
  conversation, so a client cannot send a note that would end up in the database or the logs.

The bodies forbid unknown fields, so a client can never set ``state``, ``contact_released`` or a
candidate id: those are decided by the server.
"""

from datetime import UTC, datetime
from typing import Annotated, Self

from pydantic import AfterValidator, BaseModel, ConfigDict

from skillmatch.modules.candidates import CandidateProjection
from skillmatch.modules.interactions.models import Interest, InterestState, MatchState, MutualMatch


def _to_utc(value: datetime) -> datetime:
    """Return a datetime as timezone-aware UTC."""
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


UtcDatetime = Annotated[datetime, AfterValidator(_to_utc)]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CompanyInterestCreate(_Request):
    """A company's decision about a pseudonymised candidate, for one of its vacancies."""

    vacancy_id: int
    candidate_id: int


class CandidateInterestCreate(_Request):
    """A candidate's decision about one of a company's vacancies."""

    vacancy_id: int


class InterestRead(BaseModel):
    """State of the caller's own interest; no id of the other party beyond the vacancy."""

    model_config = ConfigDict(from_attributes=True)

    vacancy_id: int
    state: InterestState
    created_at: UtcDatetime
    updated_at: UtcDatetime
    withdrawn_at: UtcDatetime | None = None

    @classmethod
    def from_interest(cls, interest: Interest) -> Self:
        """Build from the stored row, which already belongs to the caller."""
        return cls.model_validate(interest)


class CompanyCandidateInterestRead(BaseModel):
    """An active candidate interest with only the consented discovery projection."""

    candidate_id: int
    vacancy_id: int
    state: InterestState
    created_at: UtcDatetime
    updated_at: UtcDatetime
    profile: CandidateProjection

    @classmethod
    def from_interest(cls, interest: Interest, *, profile: CandidateProjection) -> Self:
        """Build the company-facing view without account identity or contact fields."""
        return cls(
            candidate_id=interest.candidate_id,
            vacancy_id=interest.vacancy_id,
            state=InterestState(interest.state),
            created_at=_to_utc(interest.created_at),
            updated_at=_to_utc(interest.updated_at),
            profile=profile,
        )


class CandidateIncomingInterestRead(BaseModel):
    """A company's active signal shown to the candidate without revealing its identity."""

    vacancy_id: int
    vacancy_title: str
    state: InterestState
    created_at: UtcDatetime

    @classmethod
    def from_interest(cls, interest: Interest, *, vacancy_title: str) -> Self:
        """Build the candidate-safe signal view."""
        return cls(
            vacancy_id=interest.vacancy_id,
            vacancy_title=vacancy_title,
            state=InterestState(interest.state),
            created_at=_to_utc(interest.created_at),
        )


class ContactRead(BaseModel):
    """Contact details of the other party of a released match.

    Only a match whose ``contact_released`` is true produces this object, and only for its two
    parties. A name is included because it is what a person needs in order to reply; nothing
    else about the account (ids, status, role, hash) is ever read.
    """

    name: str | None = None
    email: str


class MatchRead(BaseModel):
    """A mutual match and, after candidate permission, the other party's contact.

    ``contact`` is ``null`` until the candidate releases it for this active match. Withdrawing an
    interest closes the match and takes the contact away at the same time, in the same transaction.
    """

    id: int
    vacancy_id: int
    candidate_id: int
    company_id: int
    state: MatchState
    contact_released: bool
    created_at: UtcDatetime
    closed_at: UtcDatetime | None = None
    contact: ContactRead | None = None

    @classmethod
    def from_match(cls, match: MutualMatch, contact: ContactRead | None) -> Self:
        """Build from the stored match and the contact the caller is allowed to see."""
        return cls(
            id=match.id,
            vacancy_id=match.vacancy_id,
            candidate_id=match.candidate_id,
            company_id=match.company_id,
            state=MatchState(match.state),
            contact_released=match.contact_released,
            created_at=_to_utc(match.created_at),
            closed_at=_to_utc(match.closed_at) if match.closed_at is not None else None,
            contact=contact if match.contact_released else None,
        )


class InterestResponse(BaseModel):
    """What the API returns after expressing or withdrawing interest.

    ``match`` is ``null`` while only one side has expressed interest. A mutual match still does not
    release contact until the candidate explicitly authorizes it.
    """

    interest: InterestRead
    match: MatchRead | None = None


class InterestOutcome:
    """Outcome of one decision, as the service hands it back before the response is shaped.

    It keeps the stored rows, because only the service knows whether the other party is a company
    or a candidate and therefore which contact the caller may see.
    """

    __slots__ = ("interest", "match")

    def __init__(self, interest: Interest, match: MutualMatch | None) -> None:
        """Store the rows produced by one decision."""
        self.interest = interest
        self.match = match

    def as_response(self, contact: ContactRead | None) -> InterestResponse:
        """Build the HTTP response, with ``contact`` only when the match is released."""
        return InterestResponse(
            interest=InterestRead.from_interest(self.interest),
            match=(MatchRead.from_match(self.match, contact) if self.match is not None else None),
        )
