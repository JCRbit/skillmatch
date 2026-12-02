"""Administration endpoints: the audit trail and the deletion queue (B-08).

Every route requires the ``ADMIN`` role, enforced by the router-level dependency, so a candidate
or a company user gets ``403`` before any query runs. Nothing here returns an email, a name or a
raw identifier: the audit trail speaks in opaque references and the queue in job ids.

* ``GET /admin/audit-events``: page through the audit trail (the read is itself audited).
* ``GET /admin/lifecycle/summary``: health of the deletion queue.
* ``GET /admin/lifecycle/jobs``: page through deletion jobs.
* ``POST /admin/lifecycle/jobs/{job_id}/retry``: put a dead job back in the queue.

These routes monitor and recover. Deletions are processed continuously by the
``skillmatch-lifecycle`` command, never by an HTTP request.
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from skillmatch.api.deps import SessionDep, require_roles
from skillmatch.api.problems import problem_responses
from skillmatch.modules.audit import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    AuditAction,
    AuditEventPage,
    AuditFilters,
    AuditOutcome,
    AuditQueryService,
    AuditResourceType,
)
from skillmatch.modules.identity.models import User, UserRole
from skillmatch.modules.lifecycle import (
    DeletionJobPage,
    DeletionJobRead,
    JobState,
    LifecycleAdminService,
    LifecycleSummary,
)

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
AdminDep = Annotated[User, Depends(require_roles(UserRole.ADMIN))]

CursorQuery = Annotated[
    int | None,
    Query(ge=1, description="Cursor: the `next_cursor` of the previous page."),
]
LimitQuery = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE, description="Page size.")]


@router.get(
    "/audit-events",
    summary="Read the audit trail",
    responses=problem_responses(401, 403, 422, 429),
)
async def list_audit_events(
    admin: AdminDep,
    session: SessionDep,
    action: AuditAction | None = None,
    outcome: AuditOutcome | None = None,
    resource_type: AuditResourceType | None = None,
    occurred_from: datetime | None = None,
    occurred_to: datetime | None = None,
    before: CursorQuery = None,
    limit: LimitQuery = DEFAULT_PAGE_SIZE,
) -> AuditEventPage:
    """Return audit events newest first.

    Events carry opaque references, never identities. Reading the trail is itself recorded as an
    ``audit.read`` event.
    """
    page = await AuditQueryService(session).read_page(
        admin.id,
        AuditFilters(
            action=action,
            outcome=outcome,
            resource_type=resource_type,
            occurred_from=occurred_from,
            occurred_to=occurred_to,
        ),
        before_id=before,
        limit=limit,
    )
    return AuditEventPage(items=page.items, next_cursor=page.next_cursor)


@router.get(
    "/lifecycle/summary",
    summary="Health of the deletion queue",
    responses=problem_responses(401, 403, 429),
)
async def lifecycle_summary(session: SessionDep) -> LifecycleSummary:
    """Count deletion jobs by state; ``stuck`` above zero means no processor is running."""
    return await LifecycleAdminService(session).summary()


@router.get(
    "/lifecycle/jobs",
    summary="List deletion jobs",
    responses=problem_responses(401, 403, 422, 429),
)
async def list_deletion_jobs(
    session: SessionDep,
    state: JobState | None = None,
    before: CursorQuery = None,
    limit: LimitQuery = DEFAULT_PAGE_SIZE,
) -> DeletionJobPage:
    """Return deletion jobs newest first, each with the confirmation of every destination."""
    return await LifecycleAdminService(session).list_jobs(
        state=state, before_id=before, limit=limit
    )


@router.post(
    "/lifecycle/jobs/{job_id}/retry",
    summary="Retry a dead deletion job",
    responses=problem_responses(401, 403, 404, 409, 422, 429),
)
async def retry_deletion_job(job_id: UUID, admin: AdminDep, session: SessionDep) -> DeletionJobRead:
    """Put a dead job back in the queue. Destinations that already confirmed are kept."""
    return await LifecycleAdminService(session).retry(admin.id, job_id)
