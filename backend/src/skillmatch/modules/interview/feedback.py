"""Feedback built from what the candidate said, with claims and suggestions kept apart (A-03).

The rule this file exists to enforce
------------------------------------
There are two things in a feedback and they are never the same thing:

* A **claim** is what the candidate said about themselves, quoted and attributed to their own
  answer. It is not a verified fact: nothing in this flow checks that a candidate really did what
  they describe, so calling it a fact would assert more than the system knows. The line is written
  as an attributed statement ("the candidate states…") and names what would verify it, so a reader
  cannot take it for a checked fact.
* A **suggestion** is advice, and it is labelled as advice. It carries no evidence by
  construction, because it reports nothing the candidate said.

Mixing the two in one paragraph is how an assistant ends up asserting things the person never
said, or presenting an unverified claim as established. They are separate types and separate
lists, and no code path turns a suggestion into a claim.

What this feedback never does
-----------------------------
It does not verify, score, rank or recommend a hiring decision. It says what the candidate claimed,
what was vague and what to prepare; checking a claim and deciding are the human's job (FR-010,
NFR-008).
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from skillmatch.modules.interview.questions import Question, QuestionSet

MIN_ANSWER_LENGTH: Final = 40
"""Answers shorter than this cannot be quoted as evidence of anything."""

CLAIM_ATTRIBUTION: Final = "El candidato afirma"
"""Prefix of every claim line.

A claim reports what the candidate said, so it is written as an attributed statement and never as
an established fact: nothing in this flow verifies it.
"""

CLAIM_VERIFICATION: Final = "Requiere verificación de la persona revisora"
"""Suffix of every claim line: what would turn the statement into a checked fact."""


class FeedbackKind(StrEnum):
    """Whether a line of feedback reports something the candidate claimed or proposes something."""

    CLAIM = "claim"
    SUGGESTION = "suggestion"


@dataclass(frozen=True)
class FeedbackItem:
    """One line of feedback.

    Attributes:
        kind: Whether it is a claim (something the candidate said) or a suggestion (advice).
        text: The line itself.
        skill: Skill it refers to, if any.
        evidence: For a claim, the candidate's own words it comes from. They are a quote, not a
            verification: nothing here checks that the claim is true. Empty for a suggestion,
            which has no evidence by definition.
        verified: Always false for a claim. No node of this flow checks a statement, so the flag
            exists to make that explicit in the result instead of leaving it to the reader; a
            suggestion has nothing to verify and keeps the default.
    """

    kind: FeedbackKind
    text: str
    skill: str | None = None
    evidence: str = ""
    verified: bool = False


@dataclass(frozen=True)
class Feedback:
    """Feedback of one interview, with its sources.

    Attributes:
        claims: What the candidate said that the flow can quote. Unverified by design: they are
            the candidate's own words, not facts the system has checked.
        suggestions: What to prepare next, explicitly advice.
        covered_skills: Skills the candidate answered with substance.
        uncovered_skills: Skills that got no substantive answer.
        sources: Documents the feedback was built from.
    """

    claims: tuple[FeedbackItem, ...]
    suggestions: tuple[FeedbackItem, ...]
    covered_skills: tuple[str, ...]
    uncovered_skills: tuple[str, ...]
    sources: tuple[str, ...]

    @property
    def is_empty(self) -> bool:
        """Whether nothing at all was collected, which makes the feedback useless."""
        return not self.claims and not self.suggestions


def _shorten(text: str, limit: int = 160) -> str:
    """Return the text trimmed to a quotable length, on a word boundary when possible."""
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    cut = collapsed[:limit]
    boundary = cut.rfind(" ")
    return (cut[:boundary] if boundary > 0 else cut).rstrip() + "…"


def build_feedback(
    question_set: QuestionSet,
    answers: dict[str, str],
    *,
    sources: tuple[str, ...] = (),
) -> Feedback:
    """Build the feedback of an interview from its answers.

    Args:
        question_set: The questions that were asked, with their versions.
        answers: Answer per question id. A question with no key was not answered.
        sources: Additional documents the context came from, cited as they are.

    Returns:
        The feedback, with the candidate's claims and the suggestions in separate lists.
    """
    claims: list[FeedbackItem] = []
    suggestions: list[FeedbackItem] = []
    covered: list[str] = []
    uncovered: list[str] = []

    for question in question_set.questions:
        answer = " ".join((answers.get(question.question_id) or "").split())
        if len(answer) >= MIN_ANSWER_LENGTH:
            covered.append(question.skill)
            claims.append(
                FeedbackItem(
                    kind=FeedbackKind.CLAIM,
                    text=_claim_line(question.skill, answer),
                    skill=question.skill,
                    evidence=answer,
                )
            )
            continue

        uncovered.append(question.skill)
        suggestions.append(
            FeedbackItem(
                kind=FeedbackKind.SUGGESTION,
                text=_suggestion_for(question),
                skill=question.skill,
            )
        )

    return Feedback(
        claims=tuple(claims),
        suggestions=tuple(suggestions),
        covered_skills=tuple(dict.fromkeys(covered)),
        uncovered_skills=tuple(dict.fromkeys(uncovered)),
        sources=(
            f"role_profiles_v{question_set.profile_version}.json",
            f"skills_taxonomy_v{question_set.taxonomy_version}",
            *sources,
        ),
    )


def _claim_line(skill: str, answer: str) -> str:
    """Return the claim as an attributed statement, never as a verified fact."""
    return f"{CLAIM_ATTRIBUTION} sobre «{skill}»: {_shorten(answer)} ({CLAIM_VERIFICATION})."


def _suggestion_for(question: Question) -> str:
    """Return the advice for a skill that got no substantive answer."""
    return (
        f"Prepara un ejemplo concreto de «{question.skill}»: qué hiciste, con qué lo comprobaste "
        "y qué aprendiste. Una respuesta con un caso real se recuerda más que una definición."
    )


__all__: tuple[str, ...] = (
    "CLAIM_ATTRIBUTION",
    "CLAIM_VERIFICATION",
    "MIN_ANSWER_LENGTH",
    "Feedback",
    "FeedbackItem",
    "FeedbackKind",
    "build_feedback",
)
