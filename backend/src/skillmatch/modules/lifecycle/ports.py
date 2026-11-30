"""The contract a destination of derived data must fulfil.

A *destination* is anything that holds copies derived from a candidate's data: a search index, a
vector store, a cache. Each one is wrapped in an adapter that implements :class:`DerivedIndexPort`
and is registered with the processor. Adapters live in the module that owns the data they clean
(or in the integration that owns the external system), never here: the lifecycle module knows the
*protocol* of deletion, not the data.

Three things are kept apart on purpose:

* **Immediate invalidation** happens in the request transaction (the data stops being served).
* **Effective deletion** is ``purge``: the destination removes its copies.
* **Confirmation** is ``verify``: the destination checks, by looking, that nothing is left.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from skillmatch.modules.lifecycle.models import JobKind, PurgeScope


@dataclass(frozen=True, slots=True)
class PurgeRequest:
    """What to purge: the data derived from one candidate, within a scope."""

    candidate_id: int
    scope: PurgeScope
    kind: JobKind


class Verification(StrEnum):
    """Result of checking a destination after a purge."""

    ABSENT = "absent"
    """The destination holds nothing it should not hold."""

    STILL_PRESENT = "still_present"
    """Something is left: the attempt failed and will be retried."""

    SUPERSEDED = "superseded"
    """The request no longer applies (for example the consent was granted again). Counts as
    confirmed: there is nothing left to delete that the candidate does not allow."""


class DerivedIndexPort(Protocol):
    """A destination of derived data. Both operations must be idempotent."""

    @property
    def name(self) -> str:
        """Stable name of the destination; it identifies the confirmation row of a job."""
        ...

    async def purge(self, request: PurgeRequest) -> None:
        """Remove the destination's copies. Purging what is already gone must succeed."""
        ...

    async def verify(self, request: PurgeRequest) -> Verification:
        """Check that nothing that should be gone is left, by inspecting the destination."""
        ...
