"""Load and validate the versioned interview prompt registry."""

import hashlib
import json
import re
from dataclasses import dataclass
from importlib import resources
from typing import Any


class PromptRegistryError(ValueError):
    """Raised when the prompt registry is invalid."""


@dataclass(frozen=True)
class PromptTemplate:
    """A prompt template with its declared content hash."""

    prompt_id: str
    version: str
    description: str
    content: str
    sha256: str


@dataclass(frozen=True)
class PromptRegistry:
    """Versioned collection of interview prompt templates."""

    schema_version: int
    registry_version: int
    prompts: tuple[PromptTemplate, ...]


def _reject_unknown_fields(
    record: dict[str, Any],
    allowed: set[str],
    context: str,
) -> None:
    unknown = set(record) - allowed
    if unknown:
        raise PromptRegistryError(f"{context}: unknown fields: {sorted(unknown)}")


def _require_string(
    record: dict[str, Any],
    field: str,
    context: str,
) -> str:
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise PromptRegistryError(f"{context}: '{field}' must be a non-empty string")
    return value


def _require_version(
    record: dict[str, Any],
    field: str,
    context: str,
) -> int:
    value = record.get(field)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise PromptRegistryError(f"{context}: '{field}' must be a positive integer")
    return value


def _parse_prompt(record: object, index: int) -> PromptTemplate:
    context = f"prompts[{index}]"
    if not isinstance(record, dict):
        raise PromptRegistryError(f"{context} must be an object")

    _reject_unknown_fields(
        record,
        {"prompt_id", "version", "description", "content", "sha256"},
        context,
    )

    prompt_id = _require_string(record, "prompt_id", context)
    version = _require_string(record, "version", context)
    description = _require_string(record, "description", context)
    content = _require_string(record, "content", context)
    declared_hash = _require_string(record, "sha256", context)

    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise PromptRegistryError(f"{context}: version must follow semantic versioning")

    if not re.fullmatch(r"[0-9a-f]{64}", declared_hash):
        raise PromptRegistryError(
            f"{context}: sha256 must contain 64 lowercase hexadecimal characters"
        )

    actual_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    if actual_hash != declared_hash:
        raise PromptRegistryError(f"{context}: SHA-256 mismatch for '{prompt_id}'")

    return PromptTemplate(
        prompt_id=prompt_id,
        version=version,
        description=description,
        content=content,
        sha256=declared_hash,
    )


def load_prompt_registry() -> PromptRegistry:
    """Load the packaged prompt registry and verify every content hash."""
    resource = resources.files("skillmatch.modules.evaluation").joinpath(
        "data/prompt_registry_v1.json"
    )

    try:
        raw = json.loads(resource.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PromptRegistryError("Unable to load prompt registry") from exc

    if not isinstance(raw, dict):
        raise PromptRegistryError("Prompt registry root must be an object")

    _reject_unknown_fields(
        raw,
        {"schema_version", "registry_version", "prompts"},
        "registry",
    )

    schema_version = _require_version(raw, "schema_version", "registry")
    registry_version = _require_version(raw, "registry_version", "registry")

    if schema_version != 1:
        raise PromptRegistryError(f"Unsupported schema version: {schema_version}")

    raw_prompts = raw.get("prompts")
    if not isinstance(raw_prompts, list) or not raw_prompts:
        raise PromptRegistryError("Registry must contain at least one prompt")

    prompts = tuple(_parse_prompt(record, index) for index, record in enumerate(raw_prompts))

    identities = [(prompt.prompt_id, prompt.version) for prompt in prompts]
    if len(identities) != len(set(identities)):
        raise PromptRegistryError("Duplicate prompt ID/version")

    return PromptRegistry(
        schema_version=schema_version,
        registry_version=registry_version,
        prompts=prompts,
    )
