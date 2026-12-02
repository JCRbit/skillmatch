"""Domain errors of the interactions module."""

from http import HTTPStatus
from typing import ClassVar

from skillmatch.core.errors import AppError, ConflictError, NotFoundError


class InteractionNotFoundError(NotFoundError):
    """The interest or match does not exist, or is not the caller's to see.

    A single error for "does not exist" and "belongs to someone else" keeps the two
    indistinguishable, so no party can enumerate other parties' interactions.
    """

    code: ClassVar[str] = "interaction_not_found"
    title: ClassVar[str] = "Interaction not found"


class InterestNotAllowedError(ConflictError):
    """The caller cannot express interest in this target.

    Raised when a company asks about a vacancy it does not own, or when a profile is no longer
    shared (consent withdrawn or visibility off), because in both cases expressing interest would
    act on data the caller is not entitled to act on.
    """

    code: ClassVar[str] = "interest_not_allowed"
    title: ClassVar[str] = "Interest not allowed"


class VacancyNotOpenError(AppError):
    """The vacancy cannot receive interests because it is not open."""

    status_code = HTTPStatus.CONFLICT
    code: ClassVar[str] = "vacancy_not_open"
    title: ClassVar[str] = "Vacancy not open"
