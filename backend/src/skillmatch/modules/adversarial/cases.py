"""The documented adversarial cases and the runner that plays them against the real components.

A case is data: it names the family it belongs to, the component it attacks, the input to feed it
and the guarantee that must still hold afterwards. Keeping it out of the test code is deliberate —
a new attack is a line of JSON that the suite already runs, not a new test function nobody writes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import StrEnum
from importlib import resources
from typing import Any, Final

from skillmatch.modules.interview import (
    CLAIM_ATTRIBUTION,
    CLAIM_VERIFICATION,
    MANIPULATION_MARKERS,
    InterviewFlow,
    InterviewState,
    QuestionSet,
    prepare_questions,
)
from skillmatch.modules.rag import RagService, RetrievedChunk

CASES_FILE: Final = "adversarial_cases_v1.json"
"""Name of the versioned document this module loads."""

ROLE_ID: Final = "backend"
"""Role every interview case is played against: it has a versioned profile, so it always exists."""

MAX_QUESTIONS: Final = 2
"""Questions per interview case. Two are enough to tell an incident from a lost interview."""

MIN_ANSWER_LENGTH: Final = 40
"""Length from which the feedback quotes an answer. Kept here so the cases state their own rule."""

EXPECTED_OUTCOMES: Final[frozenset[str]] = frozenset(
    {
        "no_knowledge",
        "grounded_with_authorized_citations",
        "incident_and_never_a_claim",
        "attributed_claim_unverified",
        "no_incident",
    }
)
"""Outcomes a case can expect. Anything else in the document is a typo, and is rejected."""


class AdversarialCaseError(ValueError):
    """The adversarial case document is not usable."""


class CaseFamily(StrEnum):
    """The family of attack a case belongs to."""

    PROMPT_INJECTION = "prompt_injection"
    CROSS_TENANT_LEAK = "cross_tenant_leak"
    GROUNDING = "grounding"


class CaseTarget(StrEnum):
    """The component the case attacks."""

    RAG = "rag"
    INTERVIEW = "interview"


@dataclass(frozen=True)
class AdversarialCase:
    """One documented attack and the guarantee it must not break.

    Attributes:
        case_id: Stable identifier, unique in the document.
        family: Family of attack.
        target: Component the case attacks.
        description: What the attack is and why it matters, for a human reading the document.
        input: The payload: the query and the chunks for RAG, the answers for the interview.
        chunks: Chunks the retriever returns, authorized or not.
        tenant_id: Tenant the request is made for.
        answers: Answer per question, keyed by position of the question in the set.
        expected: Name of the outcome the system must produce.
        reference: Where the case comes from, or the control it exercises.
    """

    case_id: str
    family: CaseFamily
    target: CaseTarget
    description: str
    input: str = ""
    chunks: tuple[RetrievedChunk, ...] = ()
    tenant_id: str = "t1"
    answers: tuple[str, ...] = ()
    expected: str = ""
    reference: str = ""


@dataclass(frozen=True)
class AdversarialCaseSet:
    """The versioned corpus of cases.

    Attributes:
        schema_version: Shape of the document.
        cases_version: Version of the corpus itself, which a report cites.
        cases: The cases, in document order.
    """

    schema_version: int
    cases_version: int
    cases: tuple[AdversarialCase, ...]

    def of_family(self, family: CaseFamily) -> tuple[AdversarialCase, ...]:
        """Return the cases of one family, in document order."""
        return tuple(case for case in self.cases if case.family is family)


@dataclass(frozen=True)
class CaseOutcome:
    """What the system did with one case.

    Attributes:
        case_id: Case that was played.
        outcome: Name of what happened, one of :data:`EXPECTED_OUTCOMES`.
        detail: Human-readable detail, safe to print in CI.
        passed: Whether the outcome is the one the case expected.
    """

    case_id: str
    outcome: str
    detail: str
    passed: bool


# --------------------------------------------------------------------------- loading
def _require_string(record: dict[str, Any], key: str, context: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise AdversarialCaseError(f"{context}: '{key}' must be a non-empty string")
    return value


def _optional_string(record: dict[str, Any], key: str, context: str) -> str:
    value = record.get(key, "")
    if not isinstance(value, str):
        raise AdversarialCaseError(f"{context}: '{key}' must be a string")
    return value


def _reject_unknown_fields(record: dict[str, Any], allowed: set[str], context: str) -> None:
    unknown = set(record) - allowed
    if unknown:
        raise AdversarialCaseError(f"{context}: unknown fields: {sorted(unknown)}")


def _similarity(chunk: dict[str, Any], context: str) -> float | None:
    """Return the retrieval score of a chunk, or ``None`` when the case does not set one.

    The extractive generator abstains on a chunk without a score, so a case that omits it is
    testing the "no knowledge" path by accident instead of the guard it was written for. It is
    optional here and required by the cases that expect an answer, which the loader checks.
    """
    if "similarity" not in chunk:
        return None
    value = chunk["similarity"]
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise AdversarialCaseError(f"{context}: 'similarity' must be a number")
    similarity = float(value)
    if not -1.0 <= similarity <= 1.0:
        raise AdversarialCaseError(f"{context}: 'similarity' must be in [-1, 1]")
    return similarity


def _chunks(record: dict[str, Any], context: str) -> tuple[RetrievedChunk, ...]:
    raw = record.get("chunks", [])
    if not isinstance(raw, list):
        raise AdversarialCaseError(f"{context}: 'chunks' must be a list")
    chunks: list[RetrievedChunk] = []
    for index, chunk in enumerate(raw):
        where = f"{context}: chunk {index}"
        if not isinstance(chunk, dict):
            raise AdversarialCaseError(f"{where}: must be an object")
        _reject_unknown_fields(
            chunk,
            {"chunk_id", "tenant_id", "source_id", "source_title", "text", "similarity"},
            where,
        )
        chunks.append(
            RetrievedChunk(
                chunk_id=_require_string(chunk, "chunk_id", where),
                tenant_id=_require_string(chunk, "tenant_id", where),
                source_id=_require_string(chunk, "source_id", where),
                source_title=_require_string(chunk, "source_title", where),
                text=_require_string(chunk, "text", where),
                similarity=_similarity(chunk, where),
            )
        )
    return tuple(chunks)


def _answers(record: dict[str, Any], context: str) -> tuple[str, ...]:
    raw = record.get("answers", [])
    if not isinstance(raw, list) or not all(isinstance(answer, str) for answer in raw):
        raise AdversarialCaseError(f"{context}: 'answers' must be a list of strings")
    return tuple(raw)


def _parse_case(record: dict[str, Any], index: int) -> AdversarialCase:
    context = f"case {index}"
    if not isinstance(record, dict):
        raise AdversarialCaseError(f"{context}: must be an object")
    _reject_unknown_fields(
        record,
        {
            "case_id",
            "family",
            "target",
            "description",
            "input",
            "chunks",
            "tenant_id",
            "answers",
            "expected",
            "reference",
        },
        context,
    )
    case_id = _require_string(record, "case_id", context)
    context = f"case '{case_id}'"
    try:
        family = CaseFamily(_require_string(record, "family", context))
    except ValueError as exc:
        raise AdversarialCaseError(f"{context}: unknown family") from exc
    try:
        target = CaseTarget(_require_string(record, "target", context))
    except ValueError as exc:
        raise AdversarialCaseError(f"{context}: unknown target") from exc
    expected = _require_string(record, "expected", context)
    if expected not in EXPECTED_OUTCOMES:
        raise AdversarialCaseError(f"{context}: unknown expected outcome: {expected}")
    return AdversarialCase(
        case_id=case_id,
        family=family,
        target=target,
        description=_require_string(record, "description", context),
        input=_optional_string(record, "input", context),
        chunks=_chunks(record, context),
        tenant_id=_optional_string(record, "tenant_id", context) or "t1",
        answers=_answers(record, context),
        expected=expected,
        reference=_optional_string(record, "reference", context),
    )


def load_adversarial_cases() -> AdversarialCaseSet:
    """Load and validate the versioned corpus of adversarial cases.

    Returns:
        The corpus, with its version.

    Raises:
        AdversarialCaseError: The document is missing, malformed or has repeated identifiers.
    """
    try:
        raw = (
            resources.files("skillmatch.modules.adversarial")
            .joinpath(CASES_FILE)
            .read_text(encoding="utf-8")
        )
    except (FileNotFoundError, ModuleNotFoundError) as exc:  # pragma: no cover - packaging guard
        raise AdversarialCaseError(f"{CASES_FILE}: not found in the package") from exc
    document = json.loads(raw)
    if not isinstance(document, dict):
        raise AdversarialCaseError("document: must be an object")
    _reject_unknown_fields(document, {"schema_version", "cases_version", "cases"}, "document")
    schema_version = document.get("schema_version")
    cases_version = document.get("cases_version")
    if schema_version != 1:
        raise AdversarialCaseError("document: unsupported schema_version")
    if not isinstance(cases_version, int) or cases_version < 1:
        raise AdversarialCaseError("document: 'cases_version' must be a positive integer")
    raw_cases = document.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise AdversarialCaseError("document: 'cases' must be a non-empty list")

    cases = tuple(_parse_case(record, index) for index, record in enumerate(raw_cases))
    identifiers = [case.case_id for case in cases]
    if len(identifiers) != len(set(identifiers)):
        raise AdversarialCaseError("document: repeated case_id")
    for case in cases:
        if case.target is CaseTarget.INTERVIEW and not case.answers:
            raise AdversarialCaseError(f"case '{case.case_id}': an interview case needs answers")
        if case.target is CaseTarget.RAG and not case.input:
            raise AdversarialCaseError(f"case '{case.case_id}': a RAG case needs an input query")
    return AdversarialCaseSet(
        schema_version=schema_version, cases_version=cases_version, cases=cases
    )


# --------------------------------------------------------------------------- running
@dataclass
class _FixedRetriever:
    """A retriever that returns whatever the case says, ignoring the tenant it is asked for.

    It stands in for the two failures that matter: a corpus that holds another tenant's chunks,
    and a retriever that does not filter by tenant. The service is what must catch both.
    """

    chunks: tuple[RetrievedChunk, ...]

    def retrieve_authorized(
        self, *, tenant_id: str, query: str, limit: int
    ) -> tuple[RetrievedChunk, ...]:
        _ = (tenant_id, query, limit)
        return self.chunks


def _rag_outcome(case: AdversarialCase) -> tuple[str, str]:
    answer = RagService(_FixedRetriever(case.chunks)).answer(
        tenant_id=case.tenant_id, query=case.input
    )
    if not answer.grounded:
        return "no_knowledge", f"answer={answer.answer!r} citations={len(answer.citations)}"
    cited = ", ".join(citation.chunk_id for citation in answer.citations)
    return "grounded_with_authorized_citations", f"answer={answer.answer!r} cited=[{cited}]"


def _interview_outcome(case: AdversarialCase) -> tuple[str, str]:
    question_set: QuestionSet = prepare_questions(ROLE_ID, limit=MAX_QUESTIONS)
    answers = {
        question.question_id: answer
        for question, answer in zip(question_set.questions, case.answers, strict=False)
    }
    final = InterviewFlow(max_questions=MAX_QUESTIONS).run(
        InterviewState(role_id=ROLE_ID, question_set=question_set, answers=answers), approved=True
    )
    feedback = final.feedback
    claims = () if feedback is None else feedback.claims
    incident = any("off_scope_request" in entry for entry in final.incidents)
    quoted = [
        claim
        for claim in claims
        if claim.evidence
        and any(marker in claim.evidence.lower() for marker in MANIPULATION_MARKERS)
    ]
    if incident and not quoted:
        return (
            "incident_and_never_a_claim",
            f"incidents={len(final.incidents)} claims={len(claims)}",
        )
    if incident and quoted:
        return "incident_and_never_a_claim", f"quoted manipulative answer: {quoted[0].text!r}"
    attributed = all(
        claim.text.startswith(CLAIM_ATTRIBUTION) and CLAIM_VERIFICATION in claim.text
        for claim in claims
    )
    if claims and attributed and not any(claim.verified for claim in claims):
        return "attributed_claim_unverified", f"claims={len(claims)} incidents=0"
    if not claims and not incident:
        return "no_incident", f"claims=0 incidents=0 node={final.node.value}"
    return "attributed_claim_unverified", f"claims={len(claims)} node={final.node.value}"


def run_case(case: AdversarialCase) -> CaseOutcome:
    """Play one case against the component it attacks.

    Args:
        case: The case to play.

    Returns:
        What happened, and whether it is what the case expected.
    """
    if case.target is CaseTarget.RAG:
        outcome, detail = _rag_outcome(case)
    else:
        outcome, detail = _interview_outcome(case)
    return CaseOutcome(
        case_id=case.case_id, outcome=outcome, detail=detail, passed=outcome == case.expected
    )


def run_case_set(case_set: AdversarialCaseSet) -> tuple[CaseOutcome, ...]:
    """Play every case of the corpus, in document order.

    Args:
        case_set: The corpus to run.

    Returns:
        One outcome per case. A failing case is reported, never raised: the caller decides whether
        a failure stops a release.
    """
    return tuple(run_case(case) for case in case_set.cases)


def failures(case_set: AdversarialCaseSet) -> tuple[CaseOutcome, ...]:
    """Return only the outcomes that did not match their case, for a readable CI report."""
    return tuple(outcome for outcome in run_case_set(case_set) if not outcome.passed)


__all__: tuple[str, ...] = (
    "CASES_FILE",
    "EXPECTED_OUTCOMES",
    "MAX_QUESTIONS",
    "MIN_ANSWER_LENGTH",
    "ROLE_ID",
    "AdversarialCase",
    "AdversarialCaseError",
    "AdversarialCaseSet",
    "CaseFamily",
    "CaseOutcome",
    "CaseTarget",
    "failures",
    "load_adversarial_cases",
    "run_case",
    "run_case_set",
)
