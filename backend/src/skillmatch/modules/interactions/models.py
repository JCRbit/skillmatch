"""Interactions module models: expressed interest and the mutual match derived from it (B-07).

Two tables, one rule: **only the server decides**. A row of ``interests`` is what one party
declared; a row of ``mutual_matches`` exists only because both rows were there and the service
read them inside one transaction (US-09, US-16, FR-011).

Why the match is a table instead of a computed join
---------------------------------------------------
``mutual_matches`` records *when* the match happened. That date is what a later task needs to
decide whether the contact is still released (for example, after a consent withdrawal), and it
cannot be reconstructed from two interests that may be revoked at different times. It also makes
the "created once" requirement structural: one unique row per (candidate, vacancy).

Nothing here holds contact data, a message or an identity: a match is a fact about two parties,
not a conversation. Contact details stay in the ``users`` table and are read only through the
``MATCH`` projection of the candidates module.
"""

from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column

from skillmatch.core.database import Base

_ID_TYPE = BigInteger().with_variant(Integer(), "sqlite")
"""``BIGINT`` on PostgreSQL; SQLite only auto-increments a column declared ``INTEGER``."""


class InterestActor(StrEnum):
    """Which side of the flow declared the interest.

    It is stored, and not derived from "the row has a company and a candidate" (both rows have
    both), because the two sides see different things: a candidate must never see that a company
    is interested until the interest is mutual, and only an interest of the candidate is "the
    candidate's own".
    """

    COMPANY = "company"
    CANDIDATE = "candidate"


class InterestState(StrEnum):
    """Lifecycle of one declared interest."""

    ACTIVE = "active"
    WITHDRAWN = "withdrawn"


class MatchState(StrEnum):
    """Lifecycle of the match created by two interests."""

    ACTIVE = "active"
    CLOSED = "closed"


def _utc_now() -> datetime:
    """Return the current time as a timezone-aware UTC datetime."""
    return datetime.now(UTC)


class Interest(Base):
    """One party's interest in another party, expressed once and revocable.

    A company expresses interest in a *vacancy*, because that is what it is offering and what the
    candidate accepted; the row carries ``company_id`` too so that the vacancy is never trusted on
    its own: the service checks that the vacancy belongs to the authenticated company before
    writing anything.

    There is at most one row per ``(company, candidate, vacancy, actor)``: expressing interest
    again reactivates the same row instead of adding a second one, which is what makes the
    operation idempotent (FR-011). A match needs one active row of each actor, so a company
    repeating its interest can never match with itself.
    """

    __tablename__ = "interests"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "candidate_id",
            "vacancy_id",
            "actor",
            name="uq_interests_company_id_candidate_id_vacancy_id_actor",
        ),
        CheckConstraint("state IN ('active', 'withdrawn')", name="ck_interests_state"),
        CheckConstraint("actor IN ('company', 'candidate')", name="ck_interests_actor"),
        Index("ix_interests_candidate_id_vacancy_id", "candidate_id", "vacancy_id"),
        Index("ix_interests_vacancy_id_state", "vacancy_id", "state"),
    )

    id: Mapped[int] = mapped_column(_ID_TYPE, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vacancy_id: Mapped[int] = mapped_column(
        ForeignKey("vacancies.id", ondelete="CASCADE"), nullable=False
    )
    actor: Mapped[str] = mapped_column(String(10), nullable=False)
    state: Mapped[str] = mapped_column(
        String(10), nullable=False, default=InterestState.ACTIVE.value
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MutualMatch(Base):
    """The match the server created when both interests were active at the same time.

    ``contact_released`` is the gate the contact projection reads: it remains off when the match
    is created, turns on only after the candidate explicitly opts in for this match, and turns off
    when either side withdraws, so contact is never served without permission (FR-013, US-17).

    The unique constraint on ``(candidate_id, vacancy_id)`` is what guarantees that two
    simultaneous expressions of interest cannot create two matches.
    """

    __tablename__ = "mutual_matches"
    __table_args__ = (
        UniqueConstraint(
            "candidate_id", "vacancy_id", name="uq_mutual_matches_candidate_id_vacancy_id"
        ),
        CheckConstraint("state IN ('active', 'closed')", name="ck_mutual_matches_state"),
        Index("ix_mutual_matches_candidate_id_state", "candidate_id", "state"),
        Index("ix_mutual_matches_company_id_state", "company_id", "state"),
    )

    id: Mapped[int] = mapped_column(_ID_TYPE, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    vacancy_id: Mapped[int] = mapped_column(
        ForeignKey("vacancies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    state: Mapped[str] = mapped_column(String(10), nullable=False, default=MatchState.ACTIVE.value)
    contact_released: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
