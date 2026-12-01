"""Feedback built from what the candidate said, with facts and suggestions kept apart (A-03).

The rule this file exists to enforce
------------------------------------
A fact is something the candidate said, quoted and attributed to their own answer. A suggestion is
advice, and it is labelled as advice. Mixing the two in one paragraph is how an assistant ends up
asserting things the person never said, so they are separate types and separate lists, and no code
path turns a suggestion into a fact.

What this feedback never does
-----------------------------
It does not score, rank or recommend a hiring decision. It says what was covered, what was vague
and what to prepare; deciding is the human's job (FR-010, NFR-008).
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from skillmatch.modules.interview.questions import Question, QuestionSet

MIN_ANSWER_LENGTH: Final = 40
"""Answers shorter than this cannot be quoted as evidence of anything."""


class FeedbackKind(StrEnum):
    """Whether a line of feedback reports something said or proposes something to do."""

    FACT = "fact"
    SUGGESTION = "suggestion"


@dataclass(frozen=True)
class FeedbackItem:
    """One line of feedback.

    Attributes:
        kind: Whether it is a fact (something the candidate said) or a suggestion (advice).
        text: The line itself.
        skill: Skill it refers to, if any.
        evidence: For a fact, the candidate's own words it comes from. Empty for a suggestion,
            which has no evidence by definition.
    """

    kind: FeedbackKind
    text: str
    skill: str | None = None
    evidence: str = ""


@dataclass(frozen=True)
class Feedback:
    """Feedback of one interview, with its sources.

    Attributes:
        facts: What the candidate said that the flow can quote.
        suggestions: What to prepare next, explicitly advice.
        covered_skills: Skills the candidate answered with substance.
        uncovered_skills: Skills that got no substantive answer.
        sources: Documents the feedback was built from.
    """

    facts: tuple[FeedbackItem, ...]
    suggestions: tuple[FeedbackItem, ...]
    covered_skills: tuple[str, ...]
    uncovered_skills: tuple[str, ...]
    sources: tuple[str, ...]

    @property
    def is_empty(self) -> bool:
        """Whether nothing at all was collected, which makes the feedback useless."""
        return not self.facts and not self.suggestions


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
        The feedback, with facts and suggestions in separate lists.
    """
    facts: list[FeedbackItem] = []
    suggestions: list[FeedbackItem] = []
    covered: list[str] = []
    uncovered: list[str] = []

    for question in question_set.questions:
        answer = " ".join((answers.get(question.question_id) or "").split())
        if len(answer) >= MIN_ANSWER_LENGTH:
            covered.append(question.skill)
            facts.append(
                FeedbackItem(
                    kind=FeedbackKind.FACT,
                    text=_shorten(answer),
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
        facts=tuple(facts),
        suggestions=tuple(suggestions),
        covered_skills=tuple(dict.fromkeys(covered)),
        uncovered_skills=tuple(dict.fromkeys(uncovered)),
        sources=(
            f"role_profiles_v{question_set.profile_version}.json",
            f"skills_taxonomy_v{question_set.taxonomy_version}",
            *sources,
        ),
    )


def _suggestion_for(question: Question) -> str:
    """Return the advice for a skill that got no substantive answer."""
    return (
        f"Prepara un ejemplo concreto de «{question.skill}»: qué hiciste, con qué lo comprobaste "
        "y qué aprendiste. Una respuesta con un caso real se recuerda más que una definición."
    )


__all__: tuple[str, ...] = (
    "MIN_ANSWER_LENGTH",
    "Feedback",
    "FeedbackItem",
    "FeedbackKind",
    "build_feedback",
)
