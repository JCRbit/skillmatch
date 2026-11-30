"""Fail when the published contract loses something a consumer already relies on.

Usage, from ``backend/``::

    uv run python scripts/check_contract_compatibility.py                 # frozen vs generated
    uv run python scripts/check_contract_compatibility.py --base other.json

The frozen document lives in ``docs/api/openapi-v1.json``; the generated one is what the running
application produces. The comparison is directional: the base document is what a client was
written against, so a change is compatible when a request the client already sends is still
accepted and a response it already reads still means the same thing.

Two directions, two rules:

- **Requests** (request bodies, parameters): adding an optional input is fine, because the client
  simply never sends it. Requiring a new input, removing one, narrowing its type or removing an
  enum value is breaking.
- **Responses** (response bodies): adding a field is fine, because the client ignores what it does
  not know. Removing a field, changing its type, or widening an enum is breaking.

Anything that breaks the rule needs a new version prefix (``/api/v2``), not a silent edit.

Exit codes: ``0`` compatible, ``1`` breaking change, ``2`` could not read a document.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
FROZEN_CONTRACT = REPO_ROOT / "docs" / "api" / "openapi-v1.json"
GENERATED_CONTRACT = Path(__file__).resolve().parents[1] / "openapi.json"

Document = dict[str, Any]
Direction = str

REQUEST: Direction = "request"
RESPONSE: Direction = "response"

_HTTP_METHODS = frozenset({"get", "put", "post", "delete", "options", "head", "patch", "trace"})
_MAX_DEPTH = 12

_JSON_TYPES = frozenset({"string", "integer", "number", "boolean", "array", "object", "null"})


def _load(path: Path) -> Document:
    """Read a JSON document from ``path``."""
    document: Document = json.loads(path.read_text(encoding="utf-8"))
    return document


def _operations(document: Document) -> dict[tuple[str, str], Document]:
    """Map ``(path, method)`` to the operation object, ignoring non-operation keys."""
    operations: dict[tuple[str, str], Document] = {}
    for path, item in (document.get("paths") or {}).items():
        if not isinstance(item, dict):
            continue
        for method, operation in item.items():
            if method.lower() in _HTTP_METHODS and isinstance(operation, dict):
                operations[(path, method.lower())] = operation
    return operations


def _schemas(document: Document) -> dict[str, Document]:
    """Return the named schemas of the document."""
    components = document.get("components") or {}
    schemas = components.get("schemas") or {}
    return {name: schema for name, schema in schemas.items() if isinstance(schema, dict)}


def _missing(names: set[str], template: str) -> list[str]:
    """Return one message per name, in a stable order."""
    return [template.format(name=name) for name in sorted(names)]


# --------------------------------------------------------------------------- #
# Schema comparison
# --------------------------------------------------------------------------- #
def _ref_name(schema: object) -> str | None:
    """Return the schema name a ``$ref`` points at, or ``None``."""
    if isinstance(schema, dict):
        reference = schema.get("$ref")
        if isinstance(reference, str) and reference.startswith("#/components/schemas/"):
            return reference.rsplit("/", 1)[-1]
    return None


def _properties(schema: Document) -> dict[str, Document]:
    """Return the declared properties of a schema."""
    properties = schema.get("properties")
    return (
        {name: value for name, value in properties.items() if isinstance(value, dict)}
        if isinstance(properties, dict)
        else {}
    )


def _required(schema: Document) -> set[str]:
    """Return the names a schema marks as required."""
    required = schema.get("required")
    return (
        {name for name in required if isinstance(name, str)}
        if isinstance(required, list)
        else set()
    )


def _enum_values(schema: Document) -> set[str] | None:
    """Return the allowed values of an enum schema, or ``None`` when it is not an enum."""
    values = schema.get("enum")
    if isinstance(values, list):
        return {json.dumps(value, sort_keys=True) for value in values}
    return None


def _is_nullable(schema: Document) -> bool:
    """Whether a schema accepts ``null``."""
    if schema.get("nullable") is True:
        return True
    variants = schema.get("anyOf") or schema.get("oneOf") or []
    return any(isinstance(variant, dict) and variant.get("type") == "null" for variant in variants)


def _declared_types(schema: Document) -> set[str]:
    """Return the JSON types a schema accepts, looking through ``anyOf``/``oneOf`` and enums.

    An enum declares its own type through its values, and an array or an object declares it
    explicitly; a schema with none of those is treated as unconstrained.
    """
    declared = schema.get("type")
    if isinstance(declared, str):
        return {declared}
    if isinstance(declared, list):
        return {item for item in declared if isinstance(item, str)}

    variants = schema.get("anyOf") or schema.get("oneOf")
    if isinstance(variants, list):
        types: set[str] = set()
        for variant in variants:
            if isinstance(variant, dict):
                types |= _declared_types(variant)
        return types

    if _enum_values(schema) is not None:
        return {_json_type_of(value) for value in schema.get("enum") or []}

    if "properties" in schema or "additionalProperties" in schema:
        return {"object"}
    if "items" in schema:
        return {"array"}
    return set()


def _json_type_of(value: object) -> str:
    """Return the JSON type name of a Python value decoded from the document."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    return "object"


def _is_within(narrower: set[str], wider: set[str]) -> bool:
    """Whether ``narrower`` accepts a subset of what ``wider`` accepts.

    An empty set means "unconstrained", so it sits outside every other set. ``integer`` is a
    valid ``number``, which is why the two are not symmetric.
    """
    if not narrower or not wider:
        return True
    for name in narrower:
        if name in wider:
            continue
        if name == "integer" and "number" in wider:
            continue
        return False
    return True


def _compare_schema(
    where: str, base: object, current: object, direction: Direction, depth: int = 0
) -> list[str]:
    """Compare a schema in one direction and describe every change that breaks a client.

    Args:
        where: Human-readable location, used in the messages.
        base: The schema a client was written against.
        current: The schema the application now produces.
        direction: ``REQUEST`` or ``RESPONSE``; it decides which side is the client's contract.
        depth: Recursion guard.

    Returns:
        One line per breaking change.
    """
    if depth > _MAX_DEPTH or not isinstance(base, dict) or not isinstance(current, dict):
        return []

    problems: list[str] = []

    base_types = _declared_types(base)
    current_types = _declared_types(current)
    # The client sends a request and reads a response, so in both cases the accepted set of the
    # client's side must stay inside the accepted set of the new document.
    if base_types and not _is_within(base_types, current_types):
        problems.append(
            f"{where}: type changed from {sorted(base_types) or 'any'} "
            f"to {sorted(current_types) or 'any'}"
        )

    base_enum = _enum_values(base)
    current_enum = _enum_values(current)
    if base_enum is not None:
        if current_enum is None:
            problems.append(f"{where}: enum became a plain value")
        else:
            if direction == REQUEST:
                problems.extend(
                    f"{where}: enum value {value} is no longer accepted"
                    for value in sorted(base_enum - current_enum)
                )
            else:
                problems.extend(
                    f"{where}: enum value {value} is new to a response the client already handles"
                    for value in sorted(current_enum - base_enum)
                )

    # A shared schema is reached through a ``$ref``, which carries no type, no properties and no
    # enum of its own: what it points at is compared by name in ``compare``.
    problems.extend(_compare_references(where, base, current))
    problems.extend(_compare_properties(where, base, current, direction, depth))
    problems.extend(_compare_items(where, base, current, direction, depth))

    return problems


def _compare_references(where: str, base: Document, current: Document) -> list[str]:
    """Report a schema reference that now points somewhere else.

    ``$ref`` is how the document names a shared shape, and a ``$ref`` carries no type of its own,
    so the type comparison cannot see this: a response that starts returning another schema is a
    change of shape even when both schemas happen to declare the same types.
    """
    base_ref = _ref_name(base)
    current_ref = _ref_name(current)
    if base_ref is not None and current_ref != base_ref:
        return [f"{where}: schema changed from {base_ref} to {current_ref}"]
    return []


def _compare_properties(
    where: str, base: Document, current: Document, direction: Direction, depth: int
) -> list[str]:
    """Compare the properties of two object schemas."""
    base_properties = _properties(base)
    current_properties = _properties(current)
    if not base_properties and not current_properties:
        return []

    problems: list[str] = []
    base_required = _required(base)
    current_required = _required(current)

    if direction == REQUEST:
        # A client that already sends a body must keep being accepted: a field that appears as
        # required, whether it existed as optional or is new, breaks it.
        problems.extend(
            f"{where}: field {field!r} became required"
            for field in sorted((current_required - base_required) & set(base_properties))
        )
        problems.extend(
            f"{where}: added required request field {field!r}"
            for field in sorted((current_required - base_required) - set(base_properties))
        )
    else:
        # A client that already reads a field must keep receiving it.
        problems.extend(
            f"{where}: field {field!r} is no longer guaranteed"
            for field in sorted(base_required - current_required)
        )

    for field in sorted(set(base_properties) - set(current_properties)):
        if direction == REQUEST:
            if field in base_required:
                problems.append(f"{where}: removed required request field {field!r}")
            continue
        if field in base_required:
            problems.append(f"{where}: removed field {field!r}")
        else:
            problems.append(f"{where}: removed optional field {field!r}")

    for field in sorted(set(base_properties) & set(current_properties)):
        problems.extend(
            _compare_schema(
                f"{where}.{field}",
                base_properties[field],
                current_properties[field],
                direction,
                depth + 1,
            )
        )

    return problems


def _compare_items(
    where: str, base: Document, current: Document, direction: Direction, depth: int
) -> list[str]:
    """Compare the items of two array schemas."""
    base_items = base.get("items")
    current_items = current.get("items")
    if not isinstance(base_items, dict) or not isinstance(current_items, dict):
        return []
    return _compare_schema(f"{where}[]", base_items, current_items, direction, depth + 1)


# --------------------------------------------------------------------------- #
# Operation comparison
# --------------------------------------------------------------------------- #
def _parameters(operation: Document) -> dict[tuple[str, str], Document]:
    """Map ``(name, in)`` to a parameter object."""
    parameters = operation.get("parameters")
    if not isinstance(parameters, list):
        return {}
    return {
        (parameter["name"], parameter["in"]): parameter
        for parameter in parameters
        if isinstance(parameter, dict) and isinstance(parameter.get("name"), str)
    }


def _compare_parameters(where: str, base: Document, current: Document) -> list[str]:
    """Compare the parameters of two operations.

    Every parameter a client sends today must keep being accepted with the same meaning, so a
    removed parameter, a parameter that becomes required, or a narrowed schema is breaking.
    """
    problems: list[str] = []
    base_parameters = _parameters(base)
    current_parameters = _parameters(current)

    for key in sorted(set(current_parameters) - set(base_parameters)):
        name, location = key
        if current_parameters[key].get("required"):
            problems.append(f"{where}: added required {location} parameter {name!r}")

    for key in sorted(set(base_parameters) - set(current_parameters)):
        name, location = key
        problems.append(f"{where}: removed {location} parameter {name!r}")

    for key in sorted(set(base_parameters) & set(current_parameters)):
        name, location = key
        base_parameter = base_parameters[key]
        current_parameter = current_parameters[key]
        label = f"{where}: {location} parameter {name!r}"

        if not base_parameter.get("required") and current_parameter.get("required"):
            problems.append(f"{label} became required")
        # A parameter that stops being required only relaxes the contract: a client that already
        # sends it keeps working, and one that omitted it keeps working too.

        problems.extend(
            _compare_schema(
                label,
                base_parameter.get("schema") or {},
                current_parameter.get("schema") or {},
                REQUEST,
            )
        )

    return problems


def _content_schemas(content: object) -> dict[str, Document]:
    """Map each media type of a content object to its schema."""
    if not isinstance(content, dict):
        return {}
    return {
        media_type: media["schema"]
        for media_type, media in content.items()
        if isinstance(media, dict) and isinstance(media.get("schema"), dict)
    }


def _headers(response: object) -> dict[str, Document]:
    """Map the name of each documented response header to its object."""
    headers = response.get("headers") if isinstance(response, dict) else None
    if not isinstance(headers, dict):
        return {}
    return {name: value for name, value in headers.items() if isinstance(value, dict)}


def _compare_headers(where: str, base: object, current: object) -> list[str]:
    """Compare the documented headers of one response.

    A client that reads a header today must keep receiving it with the same meaning, so a removed
    header, or one whose schema narrows, is breaking.
    """
    problems: list[str] = []
    base_headers = _headers(base)
    current_headers = _headers(current)

    problems.extend(
        f"{where}: removed header {name!r}"
        for name in sorted(set(base_headers) - set(current_headers))
    )

    for name in sorted(set(base_headers) & set(current_headers)):
        problems.extend(
            _compare_schema(
                f"{where}: header {name!r}",
                base_headers[name].get("schema") or {},
                current_headers[name].get("schema") or {},
                RESPONSE,
            )
        )

    return problems


def _compare_operation(path: str, method: str, base: Document, current: Document) -> list[str]:
    """Compare one operation: its parameters, request body, responses and security."""
    problems: list[str] = []
    where = f"{method.upper()} {path}"

    problems.extend(_compare_parameters(where, base, current))

    base_request_body = base.get("requestBody") or {}
    current_request_body = current.get("requestBody") or {}
    if not base_request_body.get("required") and current_request_body.get("required"):
        problems.append(f"{where}: request body became required")

    base_body = _content_schemas(base_request_body.get("content"))
    current_body = _content_schemas(current_request_body.get("content"))
    problems.extend(
        f"{where}: removed request body {media_type}"
        for media_type in sorted(set(base_body) - set(current_body))
    )
    for media_type in sorted(set(base_body) & set(current_body)):
        problems.extend(
            _compare_schema(
                f"{where}: request body {media_type}",
                base_body[media_type],
                current_body[media_type],
                REQUEST,
            )
        )

    base_responses = base.get("responses") or {}
    current_responses = current.get("responses") or {}
    problems.extend(
        f"{where}: removed response {status}"
        for status in sorted(set(base_responses) - set(current_responses))
    )

    for status in sorted(set(base_responses) & set(current_responses)):
        problems.extend(
            _compare_headers(
                f"{where}: response {status}", base_responses[status], current_responses[status]
            )
        )
        base_content = _content_schemas((base_responses[status] or {}).get("content"))
        current_content = _content_schemas((current_responses[status] or {}).get("content"))
        problems.extend(
            f"{where}: removed response body {status} {media_type}"
            for media_type in sorted(set(base_content) - set(current_content))
        )
        for media_type in sorted(set(base_content) & set(current_content)):
            problems.extend(
                _compare_schema(
                    f"{where}: response {status} {media_type}",
                    base_content[media_type],
                    current_content[media_type],
                    RESPONSE,
                )
            )

    if base.get("security") and not current.get("security"):
        problems.append(f"{where}: removed the security requirement")

    return problems


# --------------------------------------------------------------------------- #
# Entry points
# --------------------------------------------------------------------------- #
def compare(base: Document, current: Document) -> list[str]:
    """List every change in ``current`` that breaks a client written against ``base``.

    Args:
        base: The published (frozen) contract.
        current: The contract generated by the application.

    Returns:
        One human-readable line per breaking change; empty when the change is compatible.
    """
    problems: list[str] = []

    base_operations = _operations(base)
    current_operations = _operations(current)
    problems.extend(
        _missing(
            {
                f"{method.upper()} {path}"
                for path, method in set(base_operations) - set(current_operations)
            },
            "removed operation {name}",
        )
    )

    base_schemas = _schemas(base)
    current_schemas = _schemas(current)
    problems.extend(_missing(set(base_schemas) - set(current_schemas), "removed schema {name}"))

    # Every named schema is compared in both directions: the same schema is usually a response in
    # one operation and part of a request body in another, and the two rules are not the same.
    for name in sorted(set(base_schemas) & set(current_schemas)):
        for direction in (REQUEST, RESPONSE):
            problems.extend(
                _compare_schema(
                    f"schema {name} ({direction})",
                    base_schemas[name],
                    current_schemas[name],
                    direction,
                )
            )

    for (path, method), operation in sorted(base_operations.items()):
        if (path, method) not in current_operations:
            continue
        problems.extend(
            _compare_operation(path, method, operation, current_operations[(path, method)])
        )

    return problems


def main(argv: list[str] | None = None) -> int:
    """Compare the frozen contract with a generated one and report breaking changes."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument(
        "--base",
        type=Path,
        default=FROZEN_CONTRACT,
        help="published contract to compare against (default: docs/api/openapi-v1.json)",
    )
    parser.add_argument(
        "--current",
        type=Path,
        default=GENERATED_CONTRACT,
        help="generated contract (default: backend/openapi.json)",
    )
    args = parser.parse_args(argv)

    try:
        base = _load(args.base)
        current = _load(args.current)
    except (OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"cannot read a contract: {exc}\n")
        return 2

    problems = compare(base, current)
    if problems:
        sys.stderr.write("Breaking changes against the published contract:\n")
        for problem in problems:
            sys.stderr.write(f"  - {problem}\n")
        sys.stderr.write(
            "A breaking change needs a new version prefix (/api/v2) and approval from the PO "
            "and from whoever consumes the contract.\n"
        )
        return 1

    sys.stdout.write("OK: the generated contract is compatible with the published one\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
