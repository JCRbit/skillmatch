"""Persisted, auditable executions of the deterministic match engine."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from skillmatch.core.database import Base


def _utc_now() -> datetime:
    """Return the current UTC time as a timezone-aware value."""
    return datetime.now(UTC)


class MatchRun(Base):
    """Immutable snapshot of one effective candidate-vacancy fit-card calculation."""

    __tablename__ = "match_runs"
    __table_args__ = (
        Index(
            "ix_match_runs_candidate_vacancy_run_at",
            "candidate_id",
            "vacancy_id",
            "run_at",
        ),
        Index(
            "ix_match_runs_input_lookup",
            "candidate_id",
            "vacancy_id",
            "rule_version",
            "input_fingerprint",
        ),
        Index("uq_match_runs_idempotency_key", "idempotency_key", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    vacancy_id: Mapped[int] = mapped_column(
        ForeignKey("vacancies.id", ondelete="CASCADE"), nullable=False
    )
    rule_version: Mapped[str] = mapped_column(String(80), nullable=False)
    input_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    result: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
