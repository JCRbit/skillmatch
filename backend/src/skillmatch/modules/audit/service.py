"""Read access to the audit trail, for administrators only.

Reading the trail is itself a sensitive action, so every page read is audited. The authorisation
(``ADMIN`` role) is enforced at the HTTP boundary; this service only runs the query and records
the access in the same transaction.
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.audit.details import AuditRead
from skillmatch.modules.audit.models import (
    AuditAction,
    AuditActorRole,
    AuditEvent,
    AuditOutcome,
    AuditResourceType,
)
from skillmatch.modules.audit.recorder import AuditActor, AuditRecorder
from skillmatch.modules.audit.schemas import AuditEventRead

MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 50


@dataclass(frozen=True, slots=True)
class AuditFilters:
    """Optional filters of a page read. Every one is an enum or a timestamp, never free text."""

    action: AuditAction | None = None
    outcome: AuditOutcome | None = None
    resource_type: AuditResourceType | None = None
    occurred_from: datetime | None = None
    occurred_to: datetime | None = None


@dataclass(frozen=True, slots=True)
class AuditPage:
    """Events of one page plus the cursor of the next one (``None`` on the last page)."""

    items: list[AuditEventRead]
    next_cursor: int | None


class AuditQueryService:
    """Lists audit events newest first, with keyset pagination."""

    def __init__(self, session: AsyncSession) -> None:
        """Bind the service to the session of the current request."""
        self._session = session
        self._recorder = AuditRecorder(session)

    async def read_page(
        self,
        admin_user_id: int,
        filters: AuditFilters,
        *,
        before_id: int | None = None,
        limit: int = DEFAULT_PAGE_SIZE,
    ) -> AuditPage:
        """Return one page and record that the administrator read it.

        Args:
            admin_user_id: The authenticated administrator.
            filters: Optional restrictions.
            before_id: Cursor: only events with a smaller id are returned.
            limit: Page size, clamped to ``1..MAX_PAGE_SIZE``.
        """
        size = max(1, min(limit, MAX_PAGE_SIZE))
        statement = select(AuditEvent).order_by(AuditEvent.id.desc()).limit(size + 1)
        if before_id is not None:
            statement = statement.where(AuditEvent.id < before_id)
        if filters.action is not None:
            statement = statement.where(AuditEvent.action == filters.action.value)
        if filters.outcome is not None:
            statement = statement.where(AuditEvent.outcome == filters.outcome.value)
        if filters.resource_type is not None:
            statement = statement.where(AuditEvent.resource_type == filters.resource_type.value)
        if filters.occurred_from is not None:
            statement = statement.where(AuditEvent.occurred_at >= filters.occurred_from)
        if filters.occurred_to is not None:
            statement = statement.where(AuditEvent.occurred_at <= filters.occurred_to)

        rows = list((await self._session.execute(statement)).scalars().all())
        page = rows[:size]
        next_cursor = page[-1].id if len(rows) > size and page else None
        items = [AuditEventRead.model_validate(row) for row in page]
        self._recorder.record(
            AuditRead(result_count=len(items)),
            actor=AuditActor(user_id=admin_user_id, role=AuditActorRole.ADMIN),
        )
        await self._session.commit()
        return AuditPage(items=items, next_cursor=next_cursor)
