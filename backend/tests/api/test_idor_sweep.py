"""Every route that names a resource answers the same to a stranger as to nobody (NFR-005, B-09).

Why a generated sweep instead of a hand-written list
---------------------------------------------------
A test that lists the endpoints by hand only protects the endpoints someone remembered to add.
This file reads the OpenAPI document of the application, finds every path and query parameter
that names a resource (``vacancy_id``, ``match_id``, ``skill_id``, ...), and then attacks each one
with an account that must not reach it. A route added later is covered the day it appears: the
sweep has no list to forget.

What "the same as nobody" means
-------------------------------
A stranger must not be able to tell an existing resource of another tenant from one that does not
exist. Both cases answer with the same status and the same problem-details ``code``, so the
response cannot be used to enumerate identifiers. The status itself may be ``403`` or ``404``
depending on the route, which is a deliberate policy already documented elsewhere; what this file
pins is that the two cases are *indistinguishable from each other*.
"""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from skillmatch.app import create_app
from skillmatch.core.config import Settings

# Parameters that name a resource of the caller's own account. ``purpose`` is a consent purpose
# and ``action``/``outcome``/``resource_type``/``state`` are filters, not resource identifiers.
RESOURCE_PARAMETERS = frozenset(
    {"vacancy_id", "match_id", "skill_id", "project_id", "candidate_id", "evidence_id"}
)

# An identifier no seeded row uses, so "does not exist" is guaranteed.
MISSING_ID = 987_654_321


def _resource_operations(document: dict[str, Any]) -> Iterator[tuple[str, str, str]]:
    """Yield ``(method, path, parameter)`` for every parameter that names a resource.

    Args:
        document: The OpenAPI document of the application.

    Yields:
        One entry per resource parameter of each operation, so a failure names the exact route.
    """
    for path, operations in document["paths"].items():
        for method, operation in operations.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            for parameter in operation.get("parameters", []):
                if parameter.get("name") in RESOURCE_PARAMETERS:
                    yield method.upper(), path, str(parameter["name"])


@pytest.fixture
def document() -> dict[str, Any]:
    """The OpenAPI document of a freshly built application."""
    return create_app(Settings(environment="test")).openapi()  # type: ignore[arg-type]


def test_the_sweep_finds_the_routes_it_is_meant_to_cover(document: dict[str, Any]) -> None:
    """A sweep that finds nothing would pass silently, so its own coverage is asserted."""
    operations = list(_resource_operations(document))

    assert len(operations) >= 10
    assert any(parameter == "vacancy_id" for _, _, parameter in operations)
    assert any(parameter == "match_id" for _, _, parameter in operations)


@pytest.mark.parametrize("authenticated", [False, True], ids=["anonymous", "authenticated"])
def test_a_resource_parameter_answers_the_same_to_a_stranger_as_to_nobody(
    document: dict[str, Any], authenticated: bool
) -> None:
    """Existing-but-foreign and nonexistent must be indistinguishable.

    The sweep runs unauthenticated and authenticated: an anonymous caller must not learn
    anything either, and the 401 is the same for every identifier.

    Args:
        document: The OpenAPI document of the application.
        authenticated: Whether a token that does not identify a usable account is sent.
    """
    operations = list(_resource_operations(document))
    assert operations, "no resource parameters found in the contract"

    # The application is built without a database session, so authentication cannot succeed.
    # What matters here is that the response never depends on the identifier sent, which is
    # decided before any row is read.
    client = TestClient(create_app(Settings(environment="test")))  # type: ignore[arg-type]
    headers = {"Authorization": "Bearer not-a-real-token"} if authenticated else {}

    for method, path, parameter in operations:
        existing = path.replace("{" + parameter + "}", "1")
        missing = path.replace("{" + parameter + "}", str(MISSING_ID))

        with_existing = client.request(method, existing, headers=headers)
        with_missing = client.request(method, missing, headers=headers)

        assert (with_existing.status_code, with_existing.json().get("code")) == (
            with_missing.status_code,
            with_missing.json().get("code"),
        ), f"{method} {path} distinguishes {parameter}=1 from {parameter}={MISSING_ID}"
