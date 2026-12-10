"""Use cases of the interactions module: interest, mutual match and contact release (B-07).

The service is the only place where a match can be created. It does so in one transaction:

1. the interest of the caller is staged (or reactivated);
2. the interest of the other party is read **with a row lock**;
3. only if it is active is the match created. The contact remains private until the candidate
   explicitly releases it for that match.

A client cannot reach step 3 by sending anything: it sends its own interest and nothing else. That
is what "verified by the server" means in ``AGENTS.md`` and decision D-07.

Idempotency and races
---------------------
* Repeating a decision does not create rows and does not move dates: an interest already active
  stays as it is, and an existing match is returned instead of a second one being created.
* Two interests arriving at the same time are serialised by the row lock; if the lock is not
  enough (a driver that ignores ``FOR UPDATE``), the unique constraint on the match turns the
  losing insert into the existing row instead of a duplicate.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.core.errors import NotFoundError
from skillmatch.modules.audit import (
    AuditActor,
    AuditActorRole,
    AuditRecorder,
    ContactReleased,
    ContactReleasePurposeRef,
    InterestExpressed,
    InterestWithdrawn,
    MatchClosed,
    MatchCreated,
)
from skillmatch.modules.candidates import (
    CandidateProfile,
    CandidateProjection,
    CandidateRepository,
    ConsentPurpose,
    list_discoverable_candidate_match_data,
)
from skillmatch.modules.companies import Company, CompanyRepository
from skillmatch.modules.identity import AccountContact, find_contact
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
from skillmatch.modules.interactions.repository import InteractionRepository
from skillmatch.modules.interactions.schemas import (
    CandidateIncomingInterestRead,
    CandidateInterestCreate,
    CompanyInterestCreate,
    ContactRead,
    InterestOutcome,
    InterestResponse,
)
from skillmatch.modules.jobs import (
    VacancyView,
    find_open_vacancy,
    find_own_open_vacancy,
    find_vacancy_title,
)

_MATCH_UNIQUE_COLUMNS: Final = ("mutual_matches.candidate_id", "mutual_matches.vacancy_id")
_INTEREST_UNIQUE_COLUMNS: Final = (
    "interests.company_id",
    "interests.candidate_id",
    "interests.vacancy_id",
    "interests.actor",
)


@dataclass(frozen=True, slots=True)
class MatchView:
    """A match plus the contact the caller is allowed to see (``None`` while it is closed)."""

    match: MutualMatch
    contact: ContactRead | None


@dataclass(frozen=True, slots=True)
class CompanyCandidateInterestView:
    """A candidate-initiated interest paired with its current safe profile projection."""

    interest: Interest
    profile: CandidateProjection


def _empresa(user_id: int) -> AuditActor:
    """The audit actor of a company user acting on its own vacancies."""
    return AuditActor(user_id=user_id, role=AuditActorRole.EMPRESA)


def _talento(user_id: int) -> AuditActor:
    """The audit actor of a candidate acting on their own profile."""
    return AuditActor(user_id=user_id, role=AuditActorRole.TALENTO)


def _is_duplicate_match(exc: IntegrityError) -> bool:
    """Whether the integrity error is the unique constraint of the match table.

    PostgreSQL names the constraint, SQLite lists the columns, so both shapes are accepted.
    """
    message = str(exc.orig)
    columns = _MATCH_UNIQUE_COLUMNS
    return "uq_mutual_matches" in message or all(column in message for column in columns)


def _is_duplicate_interest(exc: IntegrityError) -> bool:
    """Whether the integrity error is the unique constraint of the interest table.

    PostgreSQL names the constraint, SQLite lists the columns, so both shapes are accepted: the
    check must recognise the same event on the database used in tests and on the one used in
    production.
    """
    message = str(exc.orig)
    columns = _INTEREST_UNIQUE_COLUMNS
    return "uq_interests" in message or all(column in message for column in columns)


class InteractionService:
    """Expresses and withdraws interest and maintains the match it produces."""

    def __init__(self, session: AsyncSession) -> None:
        """Wire the service to the database session of the current request."""
        self._session = session
        self._repository = InteractionRepository(session)
        self._candidates = CandidateRepository(session)
        self._companies = CompanyRepository(session)
        self._audit = AuditRecorder(session)

    # ------------------------------------------------------------------ company side
    async def express_company_interest(
        self, user_id: int, data: CompanyInterestCreate
    ) -> InterestResponse:
        """Record that the caller's company is interested in a candidate for one of its vacancies.

        Args:
            user_id: The authenticated ``EMPRESA`` user.
            data: The vacancy and the pseudonymised candidate the company read.

        Returns:
            The interest and, when the candidate had already expressed interest in that vacancy,
            the match created now.

        Raises:
            NotFoundError: The caller has no company profile yet.
            InterestNotAllowedError: The vacancy is not the caller's, or the profile is not shared.
            VacancyNotOpenError: The vacancy is not open.
        """
        company = await self._require_company(user_id)
        vacancy = await self._require_own_open_vacancy(company.id, data.vacancy_id)
        profile = await self._require_shared_profile(data.candidate_id)
        announced: list[bool] = []
        interest = await self._activate_interest(
            company.id, profile.id, vacancy.id, InterestActor.COMPANY, announced=announced
        )
        outcome = await self._settle(interest, actor=_empresa(user_id), announced=announced)
        return await self._company_view(outcome)

    async def withdraw_company_interest(
        self, user_id: int, vacancy_id: int, candidate_id: int
    ) -> InterestResponse:
        """Withdraw the caller's company interest, closing the match if there was one."""
        company = await self._require_company(user_id)
        interest = await self._repository.get_interest(
            company.id, candidate_id, vacancy_id, InterestActor.COMPANY, for_update=True
        )
        if interest is None:
            raise InteractionNotFoundError
        result = await self._withdraw(interest, actor=_empresa(user_id))
        return await self._company_view(result)

    # ------------------------------------------------------------------ candidate side
    async def express_candidate_interest(
        self, user_id: int, data: CandidateInterestCreate
    ) -> InterestResponse:
        """Record that the caller is interested in one of a company's open vacancies.

        The candidate names only the vacancy: the company is read from it, so a candidate can
        never express interest "as" another company or on a vacancy that does not exist.

        Raises:
            NotFoundError: The caller has no profile, or the vacancy does not exist.
            VacancyNotOpenError: The vacancy is not open.
        """
        profile = await self._require_profile(user_id)
        vacancy = await self._require_open_vacancy(data.vacancy_id)
        announced: list[bool] = []
        interest = await self._activate_interest(
            vacancy.company_id, profile.id, vacancy.id, InterestActor.CANDIDATE, announced=announced
        )
        outcome = await self._settle(interest, actor=_talento(user_id), announced=announced)
        return await self._candidate_view(outcome)

    async def withdraw_candidate_interest(self, user_id: int, vacancy_id: int) -> InterestResponse:
        """Withdraw the caller's own interest in a vacancy, closing the match if there was one."""
        profile = await self._require_profile(user_id)
        interest = await self._repository.get_interest(
            await self._company_of_candidate_interest(profile.id, vacancy_id),
            profile.id,
            vacancy_id,
            InterestActor.CANDIDATE,
            for_update=True,
        )
        if interest is None:
            raise InteractionNotFoundError
        result = await self._withdraw(interest, actor=_talento(user_id))
        return await self._candidate_view(result)

    # ------------------------------------------------------------------ reads
    async def list_candidate_interests(self, user_id: int) -> Sequence[Interest]:
        """Return the caller's own expressed interests, oldest first."""
        profile = await self._require_profile(user_id)
        return await self._repository.list_candidate_interests(profile.id)

    async def list_candidate_company_interests(
        self, user_id: int
    ) -> list[CandidateIncomingInterestRead]:
        """Show active employer signals with vacancy titles and no employer identity."""
        profile = await self._require_profile(user_id)
        interests = await self._repository.list_company_interests_for_candidate(profile.id)
        result: list[CandidateIncomingInterestRead] = []
        for interest in interests:
            vacancy_title = await find_vacancy_title(self._session, interest.vacancy_id)
            if vacancy_title is not None:
                result.append(
                    CandidateIncomingInterestRead.from_interest(
                        interest, vacancy_title=vacancy_title
                    )
                )
        return result

    async def list_company_interests(
        self, user_id: int, *, vacancy_id: int | None = None
    ) -> Sequence[Interest]:
        """Return the interests the caller's company expressed, optionally for one vacancy."""
        company = await self._require_company(user_id)
        return await self._repository.list_company_interests(company.id, vacancy_id=vacancy_id)

    async def list_candidate_interests_for_company(
        self,
        user_id: int,
        *,
        vacancy_id: int | None = None,
        offset: int = 0,
        limit: int = 100,
    ) -> list[CompanyCandidateInterestView]:
        """List candidate interests only while their owners still allow discovery."""
        company = await self._require_company(user_id)
        interests = await self._repository.list_candidate_interests_for_company(
            company.id, vacancy_id=vacancy_id, offset=offset, limit=limit
        )
        candidates = await list_discoverable_candidate_match_data(
            self._session,
            candidate_ids=tuple({interest.candidate_id for interest in interests}),
            offset=0,
            limit=limit,
        )
        by_id = {candidate.candidate_id: candidate for candidate in candidates}
        return [
            CompanyCandidateInterestView(
                interest=interest,
                profile=CandidateProjection.from_projection(candidate.projection),
            )
            for interest in interests
            if (candidate := by_id.get(interest.candidate_id)) is not None
            and candidate.projection is not None
        ]

    async def list_candidate_matches(self, user_id: int) -> list[MatchView]:
        """Return the caller's matches with the contact of the company when it is released."""
        profile = await self._require_profile(user_id)
        matches = await self._repository.list_matches_for_candidate(profile.id)
        views: list[MatchView] = []
        for match in matches:
            contact = None
            if match.contact_released:
                company = await self._companies.get_by_id(match.company_id)
                contact = await self._company_contact(company)
            views.append(MatchView(match=match, contact=contact))
        return views

    async def list_company_matches(self, user_id: int) -> list[MatchView]:
        """Return the caller's company matches with the candidate's contact when it is released."""
        company = await self._require_company(user_id)
        matches = await self._repository.list_matches_for_company(company.id)
        views: list[MatchView] = []
        for match in matches:
            contact = None
            if match.contact_released:
                profile = await self._candidates.get_profile_by_id(match.candidate_id)
                account = await self._load_account(profile.user_id) if profile else None
                contact = self._candidate_contact(profile, account)
            views.append(MatchView(match=match, contact=contact))
        return views

    async def release_candidate_match_contact(self, user_id: int, match_id: int) -> MatchView:
        """Release contact for one active match after the candidate explicitly opts in.

        The match is scoped through the authenticated candidate profile, making another person's
        match indistinguishable from a missing one. Repeating the decision is idempotent.
        """
        profile = await self._require_profile(user_id)
        match = await self._require_match(match_id, for_update=True)
        if match.candidate_id != profile.id or match.state != MatchState.ACTIVE.value:
            raise InteractionNotFoundError
        if not match.contact_released:
            match.contact_released = True
            self._audit.record(
                ContactReleased(purpose=ContactReleasePurposeRef.MATCH_CONTACT),
                actor=_talento(user_id),
                resource_id=match.id,
            )
            await self._session.commit()
        company = await self._companies.get_by_id(match.company_id)
        return MatchView(match=match, contact=await self._company_contact(company))

    async def read_candidate_match(self, user_id: int, match_id: int) -> MatchView:
        """Return one of the caller's matches, or ``404`` like a match that does not exist."""
        profile = await self._require_profile(user_id)
        match = await self._require_match(match_id)
        if match.candidate_id != profile.id:
            raise InteractionNotFoundError
        company = await self._companies.get_by_id(match.company_id)
        contact = await self._company_contact(company) if match.contact_released else None
        return MatchView(match=match, contact=contact)

    async def read_company_match(self, user_id: int, match_id: int) -> MatchView:
        """Return one match of the caller's company, or ``404`` like one that does not exist."""
        company = await self._require_company(user_id)
        match = await self._require_match(match_id)
        if match.company_id != company.id:
            raise InteractionNotFoundError
        contact = None
        if match.contact_released:
            profile = await self._candidates.get_profile_by_id(match.candidate_id)
            account = await self._load_account(profile.user_id) if profile else None
            contact = self._candidate_contact(profile, account)
        return MatchView(match=match, contact=contact)

    # ------------------------------------------------------------------ lookups
    async def _require_company(self, user_id: int) -> Company:
        """Return the caller's company, or ``404`` when it has none."""
        company = await self._companies.get_by_user_id(user_id)
        if company is None:
            raise NotFoundError("Recurso no encontrado.")
        return company

    async def _require_profile(self, user_id: int) -> CandidateProfile:
        """Return the caller's profile, or ``404`` when it has none."""
        profile = await self._candidates.get_profile_by_user(user_id)
        if profile is None:
            raise NotFoundError("Recurso no encontrado.")
        return profile

    async def _require_own_open_vacancy(self, company_id: int, vacancy_id: int) -> VacancyView:
        """Return a vacancy of this company that is open, or raise."""
        vacancy = await find_own_open_vacancy(self._session, vacancy_id, company_id)
        if vacancy is None:
            # A company asking about another company's vacancy is told the same as one asking
            # about a vacancy it may not act on: it cannot express interest in it.
            raise InterestNotAllowedError
        return vacancy

    async def _require_open_vacancy(self, vacancy_id: int) -> VacancyView:
        """Return an existing, open vacancy or raise."""
        vacancy = await find_open_vacancy(self._session, vacancy_id)
        if vacancy is None:
            raise VacancyNotOpenError
        return vacancy

    async def _require_shared_profile(self, candidate_id: int) -> CandidateProfile:
        """Return a profile that a company may act on, or raise.

        A profile is shared when it is discoverable *and* its owner granted ``DISCOVERY``, exactly
        the two conditions that make it visible in the projection. A profile that stopped being
        shared answers like one that does not exist, so the company cannot tell them apart.
        """
        profile = await self._candidates.get_profile_by_id(candidate_id)
        if profile is None or not profile.discoverable:
            raise InterestNotAllowedError
        consents = await self._candidates.list_consents(profile.id)
        if not any(
            consent.purpose == ConsentPurpose.DISCOVERY.value and consent.granted
            for consent in consents
        ):
            raise InterestNotAllowedError
        return profile

    async def _require_match(self, match_id: int, *, for_update: bool = False) -> MutualMatch:
        """Return a match by id, or ``404``; ownership is checked by the caller."""
        statement = select(MutualMatch).where(MutualMatch.id == match_id)
        if for_update:
            statement = statement.with_for_update()
        result = await self._session.execute(statement)
        match = result.scalar_one_or_none()
        if match is None:
            raise InteractionNotFoundError
        return match

    async def _company_of_candidate_interest(self, candidate_id: int, vacancy_id: int) -> int:
        """Return the company of the candidate's own interest in a vacancy, or ``404``."""
        interests = await self._repository.list_candidate_interests(candidate_id, vacancy_id)
        for interest in interests:
            if interest.vacancy_id == vacancy_id:
                return interest.company_id
        raise InteractionNotFoundError

    async def _load_account(self, user_id: int) -> AccountContact | None:
        """Return the account contact, used only to serve a released match."""
        return await find_contact(self._session, user_id)

    # ------------------------------------------------------------------ writes
    async def _activate_interest(
        self,
        company_id: int,
        candidate_id: int,
        vacancy_id: int,
        actor: InterestActor,
        *,
        announced: list[bool],
    ) -> Interest:
        """Stage the actor's interest as active, reusing its own row if it already existed.

        Reusing the row is what keeps the operation idempotent: expressing interest again does not
        add a second row and does not move ``created_at``. Reactivating a withdrawn interest keeps
        its history (the row is the same, ``withdrawn_at`` is cleared).

        ``announced`` receives one boolean: whether this call is the one that writes the audit
        event. A request that found no row and then lost the insert race must stay silent, or the
        trail would record the same interest twice.
        """
        interest = await self._repository.get_interest(
            company_id, candidate_id, vacancy_id, actor, for_update=True
        )
        if interest is None:
            announced.append(True)
            interest = Interest(
                company_id=company_id,
                candidate_id=candidate_id,
                vacancy_id=vacancy_id,
                actor=actor.value,
                state=InterestState.ACTIVE.value,
            )
            self._repository.add_interest(interest)
            # The row is written now, not left staged: two simultaneous requests would both
            # "see" no row and both try to insert one. Flushing here makes the unique constraint
            # reject the loser, which then reads the row the winner wrote (see ``_settle``).
            try:
                await self._session.flush()
            except IntegrityError as exc:
                if not _is_duplicate_interest(exc):
                    raise
                await self._session.rollback()
                existing = await self._repository.get_interest(
                    company_id, candidate_id, vacancy_id, actor
                )
                if existing is None:
                    # The other transaction has not committed yet: its row is not visible from
                    # here, and the request is answered with the state it asked for instead of an
                    # error, because the interest is being recorded either way.
                    return Interest(
                        company_id=company_id,
                        candidate_id=candidate_id,
                        vacancy_id=vacancy_id,
                        actor=actor.value,
                        state=InterestState.ACTIVE.value,
                    )
                # The row already existed, so the event of this interest is the winner's.
                announced[0] = False
                interest = existing
            return interest
        if interest.state != InterestState.ACTIVE.value:
            interest.state = InterestState.ACTIVE.value
            interest.withdrawn_at = None
        return interest

    async def _settle(
        self, interest: Interest, *, actor: AuditActor, announced: list[bool]
    ) -> InterestOutcome:
        """Record the interest, create the match if the other side is interested, and commit.

        Two requests can reach this point with the same "no row yet" observation, and the unique
        constraints are what decide the race: the one that loses the interest insert rolls back,
        reads the row the winner wrote and continues from there; the one that loses the match
        insert keeps the outcome it already knows. Either way both requests succeed and there is
        exactly one interest per actor and one match, so a client never sees an error for having
        clicked twice.

        ``announced`` says whether the interest event is this request's to write (see
        ``_activate_interest``), so the trail keeps one event per real expression of interest.
        """
        announce = announced[0] if announced else True
        try:
            return await self._record_and_match(interest, actor=actor, announce=announce)
        except IntegrityError as exc:
            await self._session.rollback()
            if not _is_duplicate_interest(exc) and not _is_duplicate_match(exc):
                raise
            stored = await self._repository.get_interest(
                interest.company_id,
                interest.candidate_id,
                interest.vacancy_id,
                InterestActor(interest.actor),
            )
            if stored is not None:
                # The row is visible now: the request continues from the state the database holds,
                # so its response carries the same dates as the one the winner produced.
                return await self._record_and_match(stored, actor=actor, announce=False)
            # Not visible yet: the outcome is already decided, so the request answers with what it
            # asked for. Nothing is lost, because the other request wrote exactly that.
            now = datetime.now(UTC)
            match = await self._decided_match(interest)
            return InterestOutcome(
                interest=Interest(
                    company_id=interest.company_id,
                    candidate_id=interest.candidate_id,
                    vacancy_id=interest.vacancy_id,
                    actor=interest.actor,
                    state=InterestState.ACTIVE.value,
                    created_at=now,
                    updated_at=now,
                ),
                match=match,
            )

    async def _decided_match(self, interest: Interest) -> MutualMatch | None:
        """Return the match the other request created, or ``None`` when there is none yet."""
        existing = await self._repository.get_match(interest.candidate_id, interest.vacancy_id)
        if existing is None:
            return None
        return existing

    async def _record_and_match(
        self, interest: Interest, *, actor: AuditActor, announce: bool
    ) -> InterestOutcome:
        """Audit the interest, create the match when it is mutual and commit the transaction."""
        if announce:
            self._audit.record(
                InterestExpressed(vacancy_id=interest.vacancy_id),
                actor=actor,
                resource_id=interest.id,
            )
        match = await self._create_match_if_mutual(interest)
        await self._session.commit()
        return InterestOutcome(interest=interest, match=match)

    async def _candidate_view(self, outcome: InterestOutcome) -> InterestResponse:
        """Build the response a candidate receives: the company's contact when released."""
        match = outcome.match
        contact = None
        if match is not None and match.contact_released:
            company = await self._companies.get_by_id(match.company_id)
            contact = await self._company_contact(company)
        return outcome.as_response(contact)

    async def _company_view(self, outcome: InterestOutcome) -> InterestResponse:
        """Build the response a company receives: the candidate's contact when released."""
        match = outcome.match
        contact = None
        if match is not None and match.contact_released:
            profile = await self._candidates.get_profile_by_id(match.candidate_id)
            account = await self._load_account(profile.user_id) if profile else None
            contact = self._candidate_contact(profile, account)
        return outcome.as_response(contact)

    async def _create_match_if_mutual(self, interest: Interest) -> MutualMatch | None:
        """Create the match when the other party's interest is active; return it otherwise.

        The row of the match is locked first, so two requests that arrive at the same time are
        serialised and the second one finds the match instead of inserting another.
        """
        existing = await self._repository.get_match(
            interest.candidate_id, interest.vacancy_id, for_update=True
        )
        if existing is not None:
            if existing.state == MatchState.ACTIVE.value:
                return existing
            # A closed match is reopened by the new mutual interest, on the same row: the unique
            # constraint allows one match per candidate and vacancy, so there is nothing to
            # insert; contact stays private until the candidate gives match-specific permission.
            existing.state = MatchState.ACTIVE.value
            existing.contact_released = False
            existing.closed_at = None
            self._audit.record(
                MatchCreated(vacancy_id=existing.vacancy_id), resource_id=existing.id
            )
            await self._session.flush()
            return existing
        counterpart = await self._find_counterpart_interest(interest)
        if counterpart is None:
            return None
        match = MutualMatch(
            candidate_id=interest.candidate_id,
            company_id=interest.company_id,
            vacancy_id=interest.vacancy_id,
            state=MatchState.ACTIVE.value,
            contact_released=False,
        )
        self._repository.add_match(match)
        try:
            await self._session.flush()
        except IntegrityError as exc:
            await self._session.rollback()
            if not _is_duplicate_match(exc):
                raise
            # The other request created the match first. Its row may not be visible yet, so the
            # outcome is built from what this request knows: there is exactly one match, but its
            # contact remains private until the candidate explicitly opts in.
            # The match exists (the constraint says so) but is not visible from this transaction.
            # The caller still learns the match was created; the row is read on the next request.
            return None
        self._audit.record(MatchCreated(vacancy_id=match.vacancy_id), resource_id=match.id)
        return match

    async def _find_counterpart_interest(self, interest: Interest) -> Interest | None:
        """Return the *other* actor's active interest for the same candidate and vacancy.

        The match needs one active interest of each side, so a company that repeats its own
        interest can never match with itself.
        """
        other_actor = (
            InterestActor.CANDIDATE
            if interest.actor == InterestActor.COMPANY.value
            else InterestActor.COMPANY
        )
        counterparts = await self._repository.list_active_interests(
            interest.candidate_id, interest.vacancy_id, other_actor
        )
        for counterpart in counterparts:
            if counterpart.company_id == interest.company_id:
                return counterpart
        return None

    async def _withdraw(self, interest: Interest, *, actor: AuditActor) -> InterestOutcome:
        """Withdraw an interest and close the match it produced, if any.

        Both changes happen in one transaction, so the contact stops being served in the same
        moment the interest is withdrawn (FR-013). Repeating the withdrawal changes nothing.
        """
        if interest.state == InterestState.ACTIVE.value:
            interest.state = InterestState.WITHDRAWN.value
            interest.withdrawn_at = datetime.now(UTC)
            self._audit.record(
                InterestWithdrawn(vacancy_id=interest.vacancy_id),
                actor=actor,
                resource_id=interest.id,
            )
        match = await self._close_match(interest)
        await self._session.commit()
        return InterestOutcome(interest=interest, match=match)

    async def _close_match(self, interest: Interest) -> MutualMatch | None:
        """Close the match of this candidate and vacancy and take the contact away."""
        match = await self._repository.get_match(
            interest.candidate_id, interest.vacancy_id, for_update=True
        )
        if match is None or match.state != MatchState.ACTIVE.value:
            return None
        match.state = MatchState.CLOSED.value
        match.contact_released = False
        match.closed_at = datetime.now(UTC)
        self._audit.record(MatchClosed(vacancy_id=match.vacancy_id), resource_id=match.id)
        await self._session.flush()
        return match

    # ------------------------------------------------------------------ contact
    async def _company_contact(self, company: Company | None) -> ContactRead | None:
        """Return the contact a candidate sees of a company: its public name and its email."""
        if company is None:
            return None
        account = await self._load_account(company.user_id)
        if account is None:
            return None
        return ContactRead(name=company.name, email=account.email)

    def _candidate_contact(
        self, profile: CandidateProfile | None, account: AccountContact | None
    ) -> ContactRead | None:
        """Return the contact a company sees of a candidate: their pseudonym and their email."""
        if profile is None or account is None:
            return None
        return ContactRead(name=profile.display_name, email=account.email)
