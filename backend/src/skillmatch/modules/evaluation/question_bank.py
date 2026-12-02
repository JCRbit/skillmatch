"""Load and validate the versioned A-04 interview question bank."""

import json
from dataclasses import dataclass
from importlib import resources
from typing import Any

from skillmatch.modules.role_profiles import load_role_profiles
from skillmatch.modules.skills import load_taxonomy


class QuestionBankError(ValueError):
    """Raised when the interview question bank is invalid."""


@dataclass(frozen=True)
class InterviewQuestion:
    """Represent a structured interview preparation question."""

    question_id: str
    role_id: str
    question: str
    question_type: str
    difficulty: str
    skill_id: str | None
    competency_id: str | None
    evaluation_criteria: tuple[str, ...]


@dataclass(frozen=True)
class QuestionBank:
    """Represent a versioned collection of interview questions."""

    schema_version: int
    bank_version: int
    profile_version: int
    taxonomy_version: int
    questions: tuple[InterviewQuestion, ...]


def _reject_unknown_fields(
    record: dict[str, Any],
    allowed_fields: set[str],
    context: str,
) -> None:
    """Reject fields that are not part of the expected schema."""
    unknown_fields = set(record) - allowed_fields

    if unknown_fields:
        raise QuestionBankError(
            f"Unknown fields in {context}: {', '.join(sorted(unknown_fields))}."
        )


def _require_string(record: dict[str, Any], field: str) -> str:
    """Return a non-empty string field."""
    value = record.get(field)

    if not isinstance(value, str) or not value.strip():
        raise QuestionBankError(f"Missing or invalid field '{field}'.")

    return value.strip()


def _optional_string(record: dict[str, Any], field: str) -> str | None:
    """Return an optional non-empty string field."""
    value = record.get(field)

    if value is None:
        return None

    if not isinstance(value, str) or not value.strip():
        raise QuestionBankError(f"Field '{field}' must be a non-empty string or null.")

    return value.strip()


def _require_string_list(record: dict[str, Any], field: str) -> tuple[str, ...]:
    """Return a non-empty list of unique, non-empty strings."""
    value = record.get(field)

    if not isinstance(value, list) or not value:
        raise QuestionBankError(f"Field '{field}' must be a non-empty list.")

    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise QuestionBankError(f"Field '{field}' contains an invalid value.")

    items = tuple(item.strip() for item in value)

    if len(items) != len(set(items)):
        raise QuestionBankError(f"Field '{field}' contains duplicate values.")

    return items


def _require_version(document: dict[str, Any], field: str) -> int:
    """Return a positive integer version."""
    value = document.get(field)

    if type(value) is not int or value < 1:
        raise QuestionBankError(f"Field '{field}' must be a positive integer.")

    return value


def _parse_question(
    raw_question: object,
    *,
    known_role_ids: set[str],
    skills_by_role: dict[str, set[str]],
    competencies_by_role: dict[str, set[str]],
) -> InterviewQuestion:
    """Parse and validate one interview question."""
    if not isinstance(raw_question, dict):
        raise QuestionBankError("Each question must be an object.")

    _reject_unknown_fields(
        raw_question,
        {
            "question_id",
            "role_id",
            "question",
            "question_type",
            "difficulty",
            "skill_id",
            "competency_id",
            "evaluation_criteria",
        },
        "question",
    )

    question_id = _require_string(raw_question, "question_id")
    role_id = _require_string(raw_question, "role_id")
    question = _require_string(raw_question, "question")
    question_type = _require_string(raw_question, "question_type")
    difficulty = _require_string(raw_question, "difficulty")
    skill_id = _optional_string(raw_question, "skill_id")
    competency_id = _optional_string(raw_question, "competency_id")
    evaluation_criteria = _require_string_list(raw_question, "evaluation_criteria")

    if role_id not in known_role_ids:
        raise QuestionBankError(f"Question '{question_id}' references unknown role '{role_id}'.")

    if skill_id is None and competency_id is None:
        raise QuestionBankError(f"Question '{question_id}' must reference a skill or a competency.")

    if skill_id is not None and skill_id not in skills_by_role[role_id]:
        raise QuestionBankError(
            f"Question '{question_id}' references skill '{skill_id}' "
            f"that is not part of role '{role_id}'."
        )

    if competency_id is not None and competency_id not in competencies_by_role[role_id]:
        raise QuestionBankError(
            f"Question '{question_id}' references unknown competency "
            f"'{competency_id}' for role '{role_id}'."
        )

    if question_type not in {"technical", "problem_solving", "experience"}:
        raise QuestionBankError(f"Question '{question_id}' has an unsupported question type.")

    if difficulty not in {"basic", "intermediate", "advanced"}:
        raise QuestionBankError(f"Question '{question_id}' has an unsupported difficulty.")

    return InterviewQuestion(
        question_id=question_id,
        role_id=role_id,
        question=question,
        question_type=question_type,
        difficulty=difficulty,
        skill_id=skill_id,
        competency_id=competency_id,
        evaluation_criteria=evaluation_criteria,
    )


def load_question_bank() -> QuestionBank:
    """Load the packaged question bank and validate its profile references."""
    resource = resources.files("skillmatch.modules.evaluation").joinpath(
        "data", "question_bank_v1.json"
    )

    try:
        with resource.open("r", encoding="utf-8") as file:
            document = json.load(file)
    except (OSError, json.JSONDecodeError) as error:
        raise QuestionBankError("Could not load the interview question bank.") from error

    if not isinstance(document, dict):
        raise QuestionBankError("The question bank document must be an object.")

    _reject_unknown_fields(
        document,
        {
            "schema_version",
            "bank_version",
            "profile_version",
            "taxonomy_version",
            "questions",
        },
        "question bank document",
    )

    schema_version = _require_version(document, "schema_version")
    bank_version = _require_version(document, "bank_version")
    profile_version = _require_version(document, "profile_version")
    taxonomy_version = _require_version(document, "taxonomy_version")

    if schema_version != 1:
        raise QuestionBankError(f"Unsupported schema version '{schema_version}'.")

    role_profiles = load_role_profiles()

    if profile_version != role_profiles.profile_version:
        raise QuestionBankError("Question bank profile version does not match S-03.")

    if taxonomy_version != role_profiles.taxonomy_version:
        raise QuestionBankError("Question bank taxonomy version does not match S-03.")

    raw_questions = document.get("questions")

    if not isinstance(raw_questions, list) or not raw_questions:
        raise QuestionBankError("Field 'questions' must be a non-empty list.")

    known_role_ids = {profile.role_id for profile in role_profiles.profiles}
    known_taxonomy_ids = {skill.canonical_id for skill in load_taxonomy()}
    skills_by_role = {
        profile.role_id: (
            set(profile.essential_skills)
            | set(profile.desirable_skills)
            | {skill_id for group in profile.typical_skill_groups for skill_id in group.skills}
        )
        for profile in role_profiles.profiles
    }
    if any(not skills <= known_taxonomy_ids for skills in skills_by_role.values()):
        raise QuestionBankError("A role profile references skills outside the taxonomy.")

    competencies_by_role = {
        profile.role_id: {competency.competency_id for competency in profile.reference_competencies}
        for profile in role_profiles.profiles
    }

    questions = tuple(
        _parse_question(
            raw_question,
            known_role_ids=known_role_ids,
            skills_by_role=skills_by_role,
            competencies_by_role=competencies_by_role,
        )
        for raw_question in raw_questions
    )

    question_ids = [question.question_id for question in questions]

    if len(question_ids) != len(set(question_ids)):
        raise QuestionBankError("Question identifiers must be unique.")

    return QuestionBank(
        schema_version=schema_version,
        bank_version=bank_version,
        profile_version=profile_version,
        taxonomy_version=taxonomy_version,
        questions=questions,
    )
