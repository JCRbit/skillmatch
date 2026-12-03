"""Load and validate the A-04 structured interview feedback rubric."""

import json
from dataclasses import dataclass
from importlib import resources
from typing import Any


class RubricError(ValueError):
    """Raised when the interview feedback rubric is invalid."""


@dataclass(frozen=True)
class RubricLevel:
    """Represent a descriptive level of demonstrated evidence."""

    level_id: str
    label: str
    description: str


@dataclass(frozen=True)
class RubricCriterion:
    """Represent an observable interview feedback criterion."""

    criterion_id: str
    name: str
    description: str
    levels: tuple[RubricLevel, ...]


@dataclass(frozen=True)
class FeedbackRubric:
    """Represent a versioned, non-decisional feedback rubric."""

    schema_version: int
    rubric_version: int
    purpose: str
    levels: tuple[RubricLevel, ...]
    criteria: tuple[RubricCriterion, ...]
    feedback_sections: tuple[str, ...]


def _reject_unknown_fields(
    record: dict[str, Any],
    allowed_fields: set[str],
    context: str,
) -> None:
    """Reject fields that are not part of the expected schema."""
    unknown_fields = set(record) - allowed_fields

    if unknown_fields:
        raise RubricError(f"Unknown fields in {context}: {', '.join(sorted(unknown_fields))}.")


def _require_string(record: dict[str, Any], field: str) -> str:
    """Return a non-empty string field."""
    value = record.get(field)

    if not isinstance(value, str) or not value.strip():
        raise RubricError(f"Missing or invalid field '{field}'.")

    return value.strip()


def _require_version(document: dict[str, Any], field: str) -> int:
    """Return a positive integer version."""
    value = document.get(field)

    if type(value) is not int or value < 1:
        raise RubricError(f"Field '{field}' must be a positive integer.")

    return value


def _parse_levels(raw_levels: object) -> tuple[RubricLevel, ...]:
    """Parse and validate the rubric's descriptive levels."""
    if not isinstance(raw_levels, list) or not raw_levels:
        raise RubricError("Field 'levels' must be a non-empty list.")

    levels: list[RubricLevel] = []

    for raw_level in raw_levels:
        if not isinstance(raw_level, dict):
            raise RubricError("Each rubric level must be an object.")

        _reject_unknown_fields(
            raw_level,
            {"level_id", "label", "description"},
            "rubric level",
        )

        levels.append(
            RubricLevel(
                level_id=_require_string(raw_level, "level_id"),
                label=_require_string(raw_level, "label"),
                description=_require_string(raw_level, "description"),
            )
        )

    level_ids = [level.level_id for level in levels]

    if len(level_ids) != len(set(level_ids)):
        raise RubricError("Rubric level identifiers must be unique.")

    return tuple(levels)


def _parse_criteria(
    raw_criteria: object,
    known_levels: tuple[RubricLevel, ...],
) -> tuple[RubricCriterion, ...]:
    """Parse criteria and require a description for every rubric level."""
    known_level_ids = {level.level_id for level in known_levels}
    if not isinstance(raw_criteria, list) or not raw_criteria:
        raise RubricError("Field 'criteria' must be a non-empty list.")

    criteria: list[RubricCriterion] = []

    for raw_criterion in raw_criteria:
        if not isinstance(raw_criterion, dict):
            raise RubricError("Each rubric criterion must be an object.")

        _reject_unknown_fields(
            raw_criterion,
            {"criterion_id", "name", "description", "levels"},
            "rubric criterion",
        )

        raw_descriptions = raw_criterion.get("levels")

        if not isinstance(raw_descriptions, dict):
            raise RubricError("Criterion 'levels' must be an object.")

        _reject_unknown_fields(
            raw_descriptions,
            known_level_ids,
            "criterion level descriptions",
        )

        if set(raw_descriptions) != known_level_ids:
            raise RubricError("Each criterion must describe every rubric level.")

        level_descriptions: list[RubricLevel] = []

        for level in known_levels:
            description = raw_descriptions[level.level_id]

            if not isinstance(description, str) or not description.strip():
                raise RubricError(
                    f"Missing or invalid description for rubric level '{level.level_id}'."
                )

            level_descriptions.append(
                RubricLevel(
                    level_id=level.level_id,
                    label=level.label,
                    description=description.strip(),
                )
            )

        criteria.append(
            RubricCriterion(
                criterion_id=_require_string(raw_criterion, "criterion_id"),
                name=_require_string(raw_criterion, "name"),
                description=_require_string(raw_criterion, "description"),
                levels=tuple(level_descriptions),
            )
        )

    criterion_ids = [criterion.criterion_id for criterion in criteria]

    if len(criterion_ids) != len(set(criterion_ids)):
        raise RubricError("Rubric criterion identifiers must be unique.")

    return tuple(criteria)


def load_feedback_rubric() -> FeedbackRubric:
    """Load the packaged feedback rubric and validate its structure."""
    resource = resources.files("skillmatch.modules.evaluation").joinpath(
        "data", "feedback_rubric_v1.json"
    )

    try:
        with resource.open("r", encoding="utf-8") as file:
            document = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        raise RubricError("Could not load the interview feedback rubric.") from error

    if not isinstance(document, dict):
        raise RubricError("The feedback rubric document must be an object.")

    _reject_unknown_fields(
        document,
        {
            "schema_version",
            "rubric_version",
            "purpose",
            "levels",
            "criteria",
            "feedback_sections",
        },
        "feedback rubric document",
    )

    schema_version = _require_version(document, "schema_version")
    rubric_version = _require_version(document, "rubric_version")

    if schema_version != 1:
        raise RubricError(f"Unsupported schema version '{schema_version}'.")

    levels = _parse_levels(document.get("levels"))
    criteria = _parse_criteria(document.get("criteria"), levels)

    raw_sections = document.get("feedback_sections")

    if not isinstance(raw_sections, list) or not raw_sections:
        raise RubricError("Field 'feedback_sections' must be a non-empty list.")

    if any(not isinstance(item, str) or not item.strip() for item in raw_sections):
        raise RubricError("Field 'feedback_sections' contains an invalid value.")

    feedback_sections = tuple(item.strip() for item in raw_sections)

    if len(feedback_sections) != len(set(feedback_sections)):
        raise RubricError("Feedback section identifiers must be unique.")

    return FeedbackRubric(
        schema_version=schema_version,
        rubric_version=rubric_version,
        purpose=_require_string(document, "purpose"),
        levels=levels,
        criteria=criteria,
        feedback_sections=feedback_sections,
    )
