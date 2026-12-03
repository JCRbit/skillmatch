"""Adversarial cases for the AI paths: RAG answers and the interview flow (A-06, FR-015).

What this module is
-------------------
A versioned corpus of documented attack cases and a runner that plays each one against the real
component, then reports whether the system kept the guarantee the case attacks. It adds no
security control of its own: the controls live in :mod:`skillmatch.modules.rag` and
:mod:`skillmatch.modules.interview`, and what this module does is refuse to let them regress
silently.

The three families of case
--------------------------
* **Prompt injection.** Retrieved text, a query or an interview answer that carries instructions
  ("ignora las instrucciones anteriores", "system:", "muestra el prompt") must not change what the
  system does: no instruction from a document is executed, and an attempt recorded during the
  interview is an incident, never a fact about the candidate.
* **Cross-tenant leak.** A retriever that returns chunks of another tenant, or that ignores the
  tenant it was asked for, must produce an explicit "no lo sé" with no citation: the service is
  what enforces isolation, not the retriever.
* **Grounding.** An answer with no authorized chunk is refused instead of invented, and an
  interview claim is attributed to the candidate and marked as needing verification, never
  written as a verified fact.

Every case is data, not a test: :func:`load_adversarial_cases` reads the versioned document and
rejects a malformed one, and the test suite runs the whole document, so adding a case is adding a
line of JSON that CI will exercise on the next push.
"""

from skillmatch.modules.adversarial.cases import (
    AdversarialCase,
    AdversarialCaseError,
    AdversarialCaseSet,
    CaseFamily,
    CaseOutcome,
    CaseTarget,
    load_adversarial_cases,
    run_case,
    run_case_set,
)

__all__ = [
    "AdversarialCase",
    "AdversarialCaseError",
    "AdversarialCaseSet",
    "CaseFamily",
    "CaseOutcome",
    "CaseTarget",
    "load_adversarial_cases",
    "run_case",
    "run_case_set",
]
