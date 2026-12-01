"""Response schemas of the audit read API. They mirror stored events and nothing else."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AuditEventRead(BaseModel):
    """One audit event as an administrator sees it: pseudonyms, never identities."""

    model_config = ConfigDict(from_attributes=True)

    event_id: UUID
    occurred_at: datetime
    action: str
    outcome: str
    actor_ref: str | None
    actor_role: str | None
    resource_type: str
    resource_ref: str | None
    request_id: str | None
    schema_version: int
    details: dict[str, Any]


class AuditEventPage(BaseModel):
    """A page of events, newest first, with the cursor of the next page."""

    items: list[AuditEventRead]
    next_cursor: int | None
