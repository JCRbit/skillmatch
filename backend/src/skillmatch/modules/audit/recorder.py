"""Transactional recording of audit events.

The recorder only *stages* an event on the caller's session: it never commits, rolls back or
flushes. The service that runs the business operation adds the event just before its own
``commit()``, so the operation and its event are one transaction. If staging or persisting the
event fails, the commit fails and the business change is rolled back with it; there is no window
in which an operation succeeded without its event.

Failed operations have no business change to protect. For those the service stages the event and
commits it on its own before raising the error (see ``AuthService.login``).
"""

import uuid
from dataclasses import dataclass
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.core.config import get_settings
from skillmatch.core.logging import request_id_var
from skillmatch.modules.audit.details import AuditDetails
from skillmatch.modules.audit.models import (
    CURRENT_SCHEMA_VERSION,
    AuditActorRole,
    AuditEvent,
    AuditOutcome,
)
from skillmatch.modules.audit.pseudonyms import Pseudonymizer

_USER_KIND: Final = "user"


@dataclass(frozen=True, slots=True)
class AuditActor:
    """Who performed an action: an account (when known) and its role."""

    user_id: int | None
    role: AuditActorRole


SYSTEM_ACTOR: Final = AuditActor(user_id=None, role=AuditActorRole.SYSTEM)
"""The background processing of deletions."""


class AuditRecorder:
    """Stages audit events on the session of the current request."""

    def __init__(
        self, session: AsyncSession, *, pseudonymizer: Pseudonymizer | None = None
    ) -> None:
        """Bind the recorder to a session.

        The pseudonymizer is built from the settings the first time it is needed, so creating a
        service never fails because of the audit configuration.
        """
        self._session = session
        self._pseudonymizer = pseudonymizer

    def record(
        self,
        details: AuditDetails,
        *,
        actor: AuditActor | None = None,
        resource_id: int | None = None,
        outcome: AuditOutcome = AuditOutcome.SUCCESS,
    ) -> AuditEvent:
        """Stage one event and return it.

        Args:
            details: The validated details; they also decide the action and resource type.
            actor: Who acted; ``None`` when nobody is authenticated (a failed login of an
                unknown email).
            resource_id: Internal id of the resource, or ``None`` when there is none. It is
                turned into an opaque reference and never stored.
            outcome: How the operation ended; it must be one the details schema accepts.

        Raises:
            ValueError: The outcome is not allowed for this kind of event.
        """
        if outcome not in details.outcomes:
            msg = f"{type(details).__name__} cannot be recorded with outcome {outcome.value!r}."
            raise ValueError(msg)
        event = AuditEvent(
            action=details.action.value,
            outcome=outcome.value,
            actor_ref=self._actor_ref(actor),
            actor_role=actor.role.value if actor is not None else None,
            resource_type=details.resource_type.value,
            resource_ref=self._reference(details.resource_type.value, resource_id),
            request_id=_current_request_id(),
            schema_version=CURRENT_SCHEMA_VERSION,
            details=details.model_dump(mode="json"),
        )
        self._session.add_all([event])
        return event

    def _actor_ref(self, actor: AuditActor | None) -> str | None:
        if actor is None:
            return None
        return self._reference(_USER_KIND, actor.user_id)

    def _reference(self, kind: str, identifier: int | None) -> str | None:
        if identifier is None:
            return None
        if self._pseudonymizer is None:
            self._pseudonymizer = Pseudonymizer.from_settings(get_settings())
        return self._pseudonymizer.ref(kind, identifier)


def _current_request_id() -> str | None:
    """Return the request id of the current request when it is a UUID, as 32 hex digits.

    The server generates ``uuid4().hex`` but also accepts the id a client sends. A client string
    could carry personal data however it looks, so only a value that parses as a UUID is kept,
    and it is stored in canonical form.
    """
    request_id = request_id_var.get()
    if request_id is None:
        return None
    try:
        return uuid.UUID(request_id).hex
    except ValueError:
        return None
