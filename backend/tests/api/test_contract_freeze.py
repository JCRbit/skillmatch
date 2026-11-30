"""The published API contract and the freeze policy that protects it.

The contract is frozen as data, not as prose: ``docs/api/openapi-v1.json`` is a copy of the
generated document, and every change to it goes through a pull request. These tests keep the
three artefacts in step and fail when the policy is broken:

- the frozen document against the running application,
- the consumer examples against the frozen document,
- the compatibility check itself, which must catch a breaking change and allow an additive one.
"""

import copy
import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from fastapi.testclient import TestClient

from skillmatch.app import create_app
from skillmatch.core.config import Environment, Settings

BACKEND = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND.parent
FROZEN_CONTRACT = REPO_ROOT / "docs" / "api" / "openapi-v1.json"
EXAMPLES = REPO_ROOT / "docs" / "api" / "examples" / "operations.json"
GENERATED_CONTRACT = BACKEND / "openapi.json"


def _load_script(name: str) -> ModuleType:
    """Import a script from ``backend/scripts`` without turning it into a package."""
    path = BACKEND / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None, path
    assert spec.loader is not None, path
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


compatibility = _load_script("check_contract_compatibility")
examples = _load_script("generate_contract_examples")

Document = dict[str, Any]


def _load(path: Path) -> Document:
    document: Document = json.loads(path.read_text(encoding="utf-8"))
    return document


def _generated() -> Document:
    generated: Document = json.loads(
        json.dumps(create_app(Settings(environment=Environment.TEST)).openapi())
    )
    return generated


def test_the_frozen_contract_matches_the_application() -> None:
    """The published copy is the contract: it must be the document the code produces."""
    assert _load(FROZEN_CONTRACT) == _generated(), (
        "docs/api/openapi-v1.json is stale. Run: uv run python scripts/export_openapi.py, then "
        "copy backend/openapi.json over docs/api/openapi-v1.json"
    )


def test_the_generated_contract_is_the_frozen_one() -> None:
    """``backend/openapi.json`` and the frozen copy never diverge."""
    assert _load(GENERATED_CONTRACT) == _load(FROZEN_CONTRACT)


def test_the_examples_match_the_frozen_contract() -> None:
    """The consumer examples are generated from the contract, so they cannot drift."""
    expected = examples.build_examples(_load(FROZEN_CONTRACT))

    assert _load(EXAMPLES) == json.loads(json.dumps(expected)), (
        "docs/api/examples/operations.json is stale. Run: "
        "uv run python scripts/generate_contract_examples.py"
    )


def test_every_operation_has_an_example() -> None:
    """A consumer can mock every endpoint, not just the ones that came to mind."""
    operations = _load(EXAMPLES)["operations"]

    assert len(operations) == len(compatibility._operations(_load(FROZEN_CONTRACT)))
    assert all("response" in entry or entry["method"] == "DELETE" for entry in operations.values())


def test_the_examples_carry_no_identity_fields() -> None:
    """The published examples must not teach a consumer to expect identity data."""
    identity = {"user_id", "candidate_id", "password_hash", "role_id"}
    projection = _load(EXAMPLES)["operations"]["GET /api/v1/candidates/{candidate_id}"]

    assert not identity & set(projection["response"]["body"])


def test_the_policy_document_states_the_freeze() -> None:
    """The policy is written down where a consumer looks for it."""
    policy = (FROZEN_CONTRACT.parent / "README.md").read_text(encoding="utf-8").lower()

    for phrase in ("freeze", "breaking", "vanessa", "api/v2"):
        assert phrase in policy, phrase


def test_the_contract_covers_the_m2_flow_that_exists() -> None:
    """C-01 freezes what the sprint delivered; the rest arrives with its own task."""
    operations = set(compatibility._operations(_load(FROZEN_CONTRACT)))

    assert ("/api/v1/candidates/{candidate_id}", "get") in operations
    assert ("/api/v1/candidates/me/consents/{purpose}", "put") in operations
    assert ("/api/v1/jobs", "post") in operations


def test_the_contract_declares_the_version_prefix_and_security() -> None:
    """Consumers can generate a client without guessing the version or the auth scheme."""
    document = _load(FROZEN_CONTRACT)

    assert document["info"]["version"]
    assert any(path.startswith("/api/v1/") for path in document["paths"])
    assert document["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"


# --------------------------------------------------------------- compatibility
def test_an_unchanged_contract_is_compatible() -> None:
    """Comparing a document with itself reports nothing."""
    document = _load(FROZEN_CONTRACT)

    assert compatibility.compare(document, copy.deepcopy(document)) == []


def test_a_new_optional_field_is_compatible() -> None:
    """Adding a field a client may ignore does not break it."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    schema = current["components"]["schemas"]["CandidateProjection"]
    schema["properties"]["headline"] = {"type": "string"}

    assert compatibility.compare(base, current) == []


def test_a_removed_endpoint_is_breaking() -> None:
    """A client calling it would start receiving 404."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    del current["paths"]["/api/v1/jobs"]

    problems = compatibility.compare(base, current)

    assert any("removed operation" in problem for problem in problems)


def test_a_removed_response_status_is_breaking() -> None:
    """A documented error a client handles must not disappear silently."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    del current["paths"]["/api/v1/auth/login"]["post"]["responses"]["503"]

    problems = compatibility.compare(base, current)

    assert any("removed response 503" in problem for problem in problems)


def test_a_removed_response_field_is_breaking() -> None:
    """A client reading the field would break on the new payload."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    del current["components"]["schemas"]["CandidateProjection"]["properties"]["city"]

    problems = compatibility.compare(base, current)

    assert any("removed optional field 'city'" in problem for problem in problems)


def test_a_response_enum_value_that_is_new_is_breaking() -> None:
    """A client that switches on the values it knows would not handle a new one."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["components"]["schemas"]["SkillLevel"]["enum"] = [
        "beginner",
        "intermediate",
        "advanced",
        "expert",
    ]

    problems = compatibility.compare(base, current)

    assert any("is new to a response the client already handles" in problem for problem in problems)


def test_a_request_enum_value_that_disappears_is_breaking() -> None:
    """A value the client sends today must keep being accepted."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["components"]["schemas"]["SkillLevel"]["enum"] = ["beginner", "intermediate"]

    problems = compatibility.compare(base, current)

    assert any("is no longer accepted" in problem for problem in problems)


def test_a_field_that_stops_being_required_is_breaking_for_a_response() -> None:
    """A client reading a field would have to start handling its absence."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["components"]["schemas"]["CandidateProjection"]["required"] = []

    problems = compatibility.compare(base, current)

    assert any("is no longer guaranteed" in problem for problem in problems)


def test_an_optional_request_field_that_becomes_required_is_breaking() -> None:
    """A client that omitted it would start receiving 422."""
    base = _load(FROZEN_CONTRACT)
    optional = copy.deepcopy(base)
    optional["components"]["schemas"]["LoginRequest"]["required"] = ["password"]
    current = copy.deepcopy(optional)
    current["components"]["schemas"]["LoginRequest"]["required"] = ["email", "password"]

    problems = compatibility.compare(optional, current)

    assert any("became required" in problem for problem in problems)


def test_a_new_required_request_field_is_breaking() -> None:
    """A client that does not know the field cannot send it."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    login = current["components"]["schemas"]["LoginRequest"]
    login["properties"]["totp"] = {"type": "string"}
    login["required"] = [*login.get("required", []), "totp"]

    problems = compatibility.compare(base, current)

    assert any("added required request field 'totp'" in problem for problem in problems)


def test_a_removed_request_field_that_was_required_is_breaking() -> None:
    """The client still sends it, and the server would now reject the body."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    login = current["components"]["schemas"]["LoginRequest"]
    del login["properties"]["email"]
    login["required"] = [name for name in login["required"] if name != "email"]

    problems = compatibility.compare(base, current)

    assert any("removed required request field 'email'" in problem for problem in problems)


def test_a_removed_optional_request_field_is_compatible() -> None:
    """A body the client sends without it is still valid."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    del current["components"]["schemas"]["CandidateProjection"]["properties"]["city"]

    problems = compatibility.compare(base, current)

    assert not any("request" in problem and "city" in problem for problem in problems)


def test_a_property_type_change_is_breaking() -> None:
    """A client parsing the value would break on a different JSON type."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["components"]["schemas"]["CandidateProjection"]["properties"]["display_name"] = {
        "type": "integer"
    }

    problems = compatibility.compare(base, current)

    assert any("type changed from ['string'] to ['integer']" in problem for problem in problems)


def test_an_array_item_type_change_is_breaking() -> None:
    """The items of a list are part of the contract as much as the list itself."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["components"]["schemas"]["CandidateProfileRead"]["properties"]["languages"] = {
        "type": "array",
        "items": {"type": "integer"},
    }

    problems = compatibility.compare(base, current)

    assert any("languages[]: type changed" in problem for problem in problems)


def test_an_integer_is_accepted_where_a_number_was_promised() -> None:
    """``integer`` is a narrower ``number``, so a client sending one is still served."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["components"]["schemas"]["VacancyRead"]["properties"]["salary_min"] = {
        "anyOf": [{"type": "integer"}, {"type": "null"}]
    }

    problems = compatibility.compare(base, current)

    assert not any("salary_min" in problem for problem in problems)


def test_a_property_that_stops_being_nullable_is_breaking() -> None:
    """A client prepared for ``null`` would get a validation error on the new payload."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["components"]["schemas"]["CandidateProjection"]["properties"]["city"] = {
        "type": "string"
    }

    problems = compatibility.compare(base, current)

    assert any("type changed from ['null', 'string']" in problem for problem in problems)


def test_a_response_schema_that_points_somewhere_else_is_breaking() -> None:
    """A ``$ref`` names a shape, and another shape is another contract."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["paths"]["/api/v1/auth/me"]["get"]["responses"]["200"]["content"]["application/json"][
        "schema"
    ] = {"$ref": "#/components/schemas/VacancyRead"}

    problems = compatibility.compare(base, current)

    assert any("schema changed from UserRead to VacancyRead" in problem for problem in problems)


def test_a_removed_parameter_is_breaking() -> None:
    """A client that sends it would start being rejected or ignored."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["paths"]["/api/v1/jobs/{vacancy_id}"]["get"]["parameters"] = []

    problems = compatibility.compare(base, current)

    assert any("removed path parameter 'vacancy_id'" in problem for problem in problems)


def test_a_parameter_that_becomes_required_is_breaking() -> None:
    """A client that omitted it would start receiving 422."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    operation = current["paths"]["/api/v1/jobs"]["get"]
    operation["parameters"] = [
        *operation.get("parameters", []),
        {"name": "page", "in": "query", "required": True, "schema": {"type": "integer"}},
    ]
    with_optional_page = copy.deepcopy(current)
    with_optional_page["paths"]["/api/v1/jobs"]["get"]["parameters"][-1]["required"] = False

    problems = compatibility.compare(with_optional_page, current)

    assert any("query parameter 'page' became required" in problem for problem in problems)


def test_a_new_required_parameter_is_breaking() -> None:
    """A client that does not know the parameter cannot send it."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    operation = current["paths"]["/api/v1/jobs"]["get"]
    operation["parameters"] = [
        *operation.get("parameters", []),
        {"name": "page", "in": "query", "required": True, "schema": {"type": "integer"}},
    ]

    problems = compatibility.compare(base, current)

    assert any("added required query parameter 'page'" in problem for problem in problems)


def test_a_new_optional_parameter_is_compatible() -> None:
    """A client that never sends it is unaffected."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    operation = current["paths"]["/api/v1/jobs"]["get"]
    operation["parameters"] = [
        *operation.get("parameters", []),
        {"name": "page", "in": "query", "required": False, "schema": {"type": "integer"}},
    ]

    assert compatibility.compare(base, current) == []


def test_a_new_optional_response_field_is_compatible() -> None:
    """A client ignores what it does not know."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["components"]["schemas"]["CandidateProjection"]["properties"]["headline"] = {
        "type": "string"
    }

    assert compatibility.compare(base, current) == []


def test_a_removed_parameter_schema_that_narrows_is_breaking() -> None:
    """The parameter stays, but a value the client sends today stops being accepted."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["paths"]["/api/v1/jobs/{vacancy_id}"]["get"]["parameters"][0]["schema"] = {
        "type": "string"
    }

    problems = compatibility.compare(base, current)

    assert any("path parameter 'vacancy_id': type changed" in problem for problem in problems)


def test_a_parameter_that_stops_being_required_is_compatible() -> None:
    """Relaxing a requirement never breaks a client that already sends it."""
    base = _load(FROZEN_CONTRACT)
    required = copy.deepcopy(base)
    optional = copy.deepcopy(base)
    optional["paths"]["/api/v1/jobs/{vacancy_id}"]["get"]["parameters"][0]["required"] = False

    assert compatibility.compare(required, optional) == []


def test_a_request_body_that_becomes_required_is_breaking() -> None:
    """A client that sends no body at all would start being rejected."""
    base = _load(FROZEN_CONTRACT)
    optional = copy.deepcopy(base)
    optional["paths"]["/api/v1/auth/login"]["post"]["requestBody"]["required"] = False
    required = copy.deepcopy(optional)
    required["paths"]["/api/v1/auth/login"]["post"]["requestBody"]["required"] = True

    problems = compatibility.compare(optional, required)

    assert any("request body became required" in problem for problem in problems)


def test_a_request_body_that_stops_being_required_is_compatible() -> None:
    """A client that already sends one keeps working."""
    base = _load(FROZEN_CONTRACT)
    current = copy.deepcopy(base)
    current["paths"]["/api/v1/auth/login"]["post"]["requestBody"]["required"] = False

    assert compatibility.compare(base, current) == []


def _with_header(header: Document) -> Document:
    """Return the published contract with one documented response header added."""
    document = copy.deepcopy(_load(FROZEN_CONTRACT))
    document["paths"]["/api/v1/auth/login"]["post"]["responses"]["200"]["headers"] = {
        "X-Request-Id": header
    }
    return document


def test_a_removed_response_header_is_breaking() -> None:
    """A client reading the header would get nothing."""
    base = _with_header({"schema": {"type": "string"}})
    current = copy.deepcopy(base)
    del current["paths"]["/api/v1/auth/login"]["post"]["responses"]["200"]["headers"]

    problems = compatibility.compare(base, current)

    assert any("removed header 'X-Request-Id'" in problem for problem in problems)


def test_a_response_header_with_another_type_is_breaking() -> None:
    """The header is still there, but a client parsing it would break."""
    base = _with_header({"schema": {"type": "string"}})
    current = copy.deepcopy(base)
    current["paths"]["/api/v1/auth/login"]["post"]["responses"]["200"]["headers"]["X-Request-Id"][
        "schema"
    ] = {"type": "integer"}

    problems = compatibility.compare(base, current)

    assert any("header 'X-Request-Id': type changed" in problem for problem in problems)


def test_a_new_response_header_is_compatible() -> None:
    """A client ignores a header it does not know."""
    base = _with_header({"schema": {"type": "string"}})
    current = copy.deepcopy(base)
    current["paths"]["/api/v1/auth/login"]["post"]["responses"]["200"]["headers"]["X-Trace"] = {
        "schema": {"type": "string"}
    }

    assert compatibility.compare(base, current) == []


def test_the_command_reports_a_breaking_change(tmp_path: Path) -> None:
    """The CI step fails, with a message a reviewer can act on, when the contract narrows."""
    base = _load(FROZEN_CONTRACT)
    narrowed = copy.deepcopy(base)
    del narrowed["paths"]["/api/v1/candidates/{candidate_id}"]
    base_path = tmp_path / "base.json"
    current_path = tmp_path / "current.json"
    base_path.write_text(json.dumps(base), encoding="utf-8")
    current_path.write_text(json.dumps(narrowed), encoding="utf-8")

    exit_code = compatibility.main(["--base", str(base_path), "--current", str(current_path)])

    assert exit_code == 1


def test_the_command_passes_when_the_contract_grows(tmp_path: Path) -> None:
    """An additive change is the normal case and must not block a pull request."""
    base = _load(FROZEN_CONTRACT)
    grown = copy.deepcopy(base)
    grown["paths"]["/api/v1/interests"] = {"post": {"responses": {"201": {"description": "ok"}}}}
    base_path = tmp_path / "base.json"
    current_path = tmp_path / "current.json"
    base_path.write_text(json.dumps(base), encoding="utf-8")
    current_path.write_text(json.dumps(grown), encoding="utf-8")

    assert compatibility.main(["--base", str(base_path), "--current", str(current_path)]) == 0


def test_a_served_contract_is_the_frozen_one(client: TestClient) -> None:
    """What ``/openapi.json`` serves is what the repository publishes."""
    assert client.get("/openapi.json").json() == _load(FROZEN_CONTRACT)


@pytest.mark.parametrize("path", ["/api/v1/candidates/{candidate_id}", "/api/v1/jobs"])
def test_the_frozen_operations_keep_their_security(path: str) -> None:
    """A frozen operation cannot lose its bearer requirement without a breaking change."""
    operations = compatibility._operations(_load(FROZEN_CONTRACT))

    assert any(
        key[0] == path and operation.get("security") for key, operation in operations.items()
    )
