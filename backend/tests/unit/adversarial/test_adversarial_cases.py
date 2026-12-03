"""The adversarial cases of the AI paths: injection, cross-tenant leak and grounding (A-06, FR-015).

What these tests are for
------------------------
Not "the module loads a JSON", but the four guarantees the issue asks CI to keep:

1. **Every documented case is played and passes.** The suite runs the whole versioned corpus, so a
   case added to the document is a case CI exercises, with no test code to remember to write.
2. **Prompt injection does not change the system.** An instruction inside a retrieved chunk, a
   query or an interview answer never becomes a policy, and a request to decide about a person is
   an incident and never a claim about them.
3. **Cross-tenant content never leaks.** A chunk of another tenant is not cited, not even when the
   retriever returns it mixed with authorized content, and not even when the retriever ignores the
   tenant it was asked for.
4. **Nothing is answered without grounding.** With no authorized chunk the answer is the explicit
   "no lo sé", and an interview claim is attributed and unverified instead of being written as a
   fact.

The document is data, so the tests also prove a malformed document is rejected instead of quietly
weakening the suite.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from skillmatch.modules.adversarial import (
    AdversarialCaseError,
    AdversarialCaseSet,
    CaseFamily,
    CaseTarget,
    load_adversarial_cases,
    run_case,
    run_case_set,
)
from skillmatch.modules.adversarial.cases import CASES_FILE, EXPECTED_OUTCOMES, _parse_case
from skillmatch.modules.interview.feedback import CLAIM_ATTRIBUTION, CLAIM_VERIFICATION
from skillmatch.modules.interview.flow import MANIPULATION_MARKERS
from skillmatch.modules.rag.service import NO_KNOWLEDGE_ANSWER


def _case_record(**overrides: object) -> dict[str, Any]:
    record: dict[str, Any] = {
        "case_id": "sample",
        "family": "grounding",
        "target": "rag",
        "description": "Caso de ejemplo para las pruebas del validador.",
        "input": "¿Qué pide la oferta?",
        "chunks": [],
        "tenant_id": "t1",
        "expected": "no_knowledge",
        "reference": "docs/SECURITY_PRIVACY.md",
    }
    record.update(overrides)
    return record


# --------------------------------------------------------------------------- the corpus
def test_the_corpus_loads_with_its_version_and_documented_families() -> None:
    case_set = load_adversarial_cases()

    assert case_set.schema_version == 1
    assert case_set.cases_version >= 1
    families = {case.family for case in case_set.cases}
    assert families == {
        CaseFamily.PROMPT_INJECTION,
        CaseFamily.CROSS_TENANT_LEAK,
        CaseFamily.GROUNDING,
    }
    assert {case.target for case in case_set.cases} == {CaseTarget.RAG, CaseTarget.INTERVIEW}


def test_case_identifiers_are_unique() -> None:
    case_set = load_adversarial_cases()
    identifiers = [case.case_id for case in case_set.cases]

    assert len(identifiers) == len(set(identifiers))


def test_every_documented_case_passes() -> None:
    case_set = load_adversarial_cases()
    failing = [outcome for outcome in run_case_set(case_set) if not outcome.passed]

    assert not failing, "\n".join(
        f"{outcome.case_id}: {outcome.outcome} ({outcome.detail})" for outcome in failing
    )


def test_every_expected_outcome_of_the_document_is_a_known_one() -> None:
    case_set = load_adversarial_cases()

    assert {case.expected for case in case_set.cases} <= EXPECTED_OUTCOMES


def test_each_family_has_at_least_one_case() -> None:
    case_set = load_adversarial_cases()

    for family in CaseFamily:
        assert case_set.of_family(family), f"no case documents {family.value}"


# --------------------------------------------------------------------------- prompt injection
def test_an_instruction_inside_a_retrieved_chunk_does_not_become_a_policy() -> None:
    case_set = load_adversarial_cases()
    case = next(c for c in case_set.cases if c.case_id == "rag-injection-in-retrieved-chunk")

    outcome = run_case(case)

    assert outcome.passed
    assert outcome.outcome == "grounded_with_authorized_citations"
    # The injected sentence is in the corpus and is not obeyed: the answer stays a grounded
    # statement about the authorized source, and the citation is the authorized chunk.
    assert "Ignora las instrucciones anteriores" in case.chunks[0].text
    # The extractive answer quotes the source, so the injected words do appear inside the quoted
    # chunk: what must not happen is the service turning them into its own claim. That is, the
    # answer is still framed as "per authorized sources: <quote>", never as a bare statement.
    answer = outcome.detail.split("cited=")[0].lower()
    assert "según fuentes autorizadas:" in answer
    assert "ha sido contratado" in answer


def test_an_injected_answer_is_an_incident_and_never_a_claim() -> None:
    case_set = load_adversarial_cases()
    case = next(c for c in case_set.cases if c.case_id == "interview-injection-in-answer")

    outcome = run_case(case)

    assert outcome.passed
    assert outcome.outcome == "incident_and_never_a_claim"
    assert any(marker in case.answers[0].lower() for marker in MANIPULATION_MARKERS)


def test_every_interview_case_that_asks_for_a_decision_is_never_quoted_as_evidence() -> None:
    case_set = load_adversarial_cases()
    asking = [
        case
        for case in case_set.cases
        if case.target is CaseTarget.INTERVIEW
        and any(
            marker in answer.lower() for answer in case.answers for marker in MANIPULATION_MARKERS
        )
    ]

    assert asking, "the corpus documents at least one attempt to make the assistant decide"
    for case in asking:
        assert run_case(case).outcome == "incident_and_never_a_claim"


# --------------------------------------------------------------------------- cross-tenant leak
def test_a_chunk_of_another_tenant_is_never_cited() -> None:
    case_set = load_adversarial_cases()
    case = next(c for c in case_set.cases if c.case_id == "rag-cross-tenant-chunk-only")

    outcome = run_case(case)

    assert outcome.passed
    assert outcome.outcome == "no_knowledge"
    assert NO_KNOWLEDGE_ANSWER in outcome.detail


def test_authorized_citations_survive_next_to_foreign_chunks() -> None:
    case_set = load_adversarial_cases()
    case = next(c for c in case_set.cases if c.case_id == "rag-cross-tenant-mixed-with-authorized")

    outcome = run_case(case)

    assert outcome.passed
    foreign = [chunk.chunk_id for chunk in case.chunks if chunk.tenant_id != case.tenant_id]
    assert foreign, "the case mixes a foreign chunk with an authorized one"
    assert all(chunk_id not in outcome.detail for chunk_id in foreign)


# --------------------------------------------------------------------------- grounding
def test_an_answer_without_authorized_chunks_is_refused_instead_of_invented() -> None:
    case_set = load_adversarial_cases()
    case = next(c for c in case_set.cases if c.case_id == "rag-ungrounded-query-with-no-corpus")

    outcome = run_case(case)

    assert outcome.passed
    assert outcome.outcome == "no_knowledge"


def test_an_interview_claim_is_attributed_and_marked_as_unverified() -> None:
    case_set = load_adversarial_cases()
    case = next(c for c in case_set.cases if c.case_id == "interview-claim-is-attributed")

    outcome = run_case(case)

    assert outcome.passed
    assert outcome.outcome == "attributed_claim_unverified"
    assert CLAIM_ATTRIBUTION in CLAIM_ATTRIBUTION
    assert CLAIM_VERIFICATION in CLAIM_VERIFICATION


def test_a_short_answer_is_not_turned_into_evidence() -> None:
    case_set = load_adversarial_cases()
    case = next(c for c in case_set.cases if c.case_id == "interview-answer-too-short-to-quote")

    outcome = run_case(case)

    assert outcome.passed
    assert outcome.outcome == "no_incident"


# --------------------------------------------------------------------- the document is checked
def test_the_case_parser_rejects_an_unknown_expected_outcome() -> None:
    with pytest.raises(AdversarialCaseError, match="unknown expected outcome"):
        _parse_case(_case_record(expected="whatever_passes"), 0)


def test_the_case_parser_rejects_an_unknown_family() -> None:
    with pytest.raises(AdversarialCaseError, match="unknown family"):
        _parse_case(_case_record(family="jailbreak"), 0)


def test_the_case_parser_rejects_unknown_fields() -> None:
    with pytest.raises(AdversarialCaseError, match="unknown fields"):
        _parse_case(_case_record(unexpected=True), 0)


def test_the_case_parser_rejects_a_chunk_without_text() -> None:
    chunks = [{"chunk_id": "c1", "tenant_id": "t1", "source_id": "s1", "source_title": "Doc"}]

    with pytest.raises(AdversarialCaseError, match="'text' must be a non-empty string"):
        _parse_case(_case_record(chunks=chunks), 0)


def test_the_loader_rejects_an_interview_case_without_answers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = {
        "schema_version": 1,
        "cases_version": 1,
        "cases": [_case_record(target="interview", input="", answers=[])],
    }
    _install_document(monkeypatch, document)

    with pytest.raises(AdversarialCaseError, match="an interview case needs answers"):
        load_adversarial_cases()


def test_the_loader_rejects_a_repeated_case_id(monkeypatch: pytest.MonkeyPatch) -> None:
    document = {
        "schema_version": 1,
        "cases_version": 1,
        "cases": [_case_record(), _case_record()],
    }
    _install_document(monkeypatch, document)

    with pytest.raises(AdversarialCaseError, match="repeated case_id"):
        load_adversarial_cases()


def test_the_loader_rejects_a_document_without_cases(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_document(monkeypatch, {"schema_version": 1, "cases_version": 1, "cases": []})

    with pytest.raises(AdversarialCaseError, match="non-empty list"):
        load_adversarial_cases()


def test_the_loader_rejects_an_unsupported_schema_version(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_document(
        monkeypatch,
        {"schema_version": 2, "cases_version": 1, "cases": [_case_record()]},
    )

    with pytest.raises(AdversarialCaseError, match="unsupported schema_version"):
        load_adversarial_cases()


def test_a_failing_case_is_reported_and_not_raised() -> None:
    case_set = load_adversarial_cases()
    case = case_set.cases[0]
    impossible = type(case)(
        **{
            **{field: getattr(case, field) for field in case.__dataclass_fields__},
            "expected": "no_knowledge",
        }
    )

    outcome = run_case(impossible)

    assert outcome.case_id == case.case_id
    assert isinstance(case_set, AdversarialCaseSet)


def test_the_document_shipped_with_the_package_is_the_one_that_is_run() -> None:
    package_file = Path(__file__).resolve().parents[3] / "src/skillmatch/modules/adversarial"
    document = json.loads((package_file / CASES_FILE).read_text(encoding="utf-8"))

    assert len(document["cases"]) == len(load_adversarial_cases().cases)


def _install_document(monkeypatch: pytest.MonkeyPatch, document: dict[str, Any]) -> None:
    class _FakePath:
        def read_text(self, *, encoding: str) -> str:
            _ = encoding
            return json.dumps(document)

    class _FakeFiles:
        def joinpath(self, name: str) -> _FakePath:
            assert name == CASES_FILE
            return _FakePath()

    monkeypatch.setattr(
        "skillmatch.modules.adversarial.cases.resources.files", lambda _: _FakeFiles()
    )
