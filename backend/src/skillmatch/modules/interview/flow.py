"""The interview graph: six nodes, one error path, and a human before anything is saved (A-03).

The graph
---------
``get_context`` → ``prepare_questions`` → ``collect_answers`` → ``generate_feedback`` →
``human_review`` → ``save_result``, with ``error_handling`` as the only branch out of any step.

Each node is a function from an immutable :class:`InterviewState` to a new one, and
:class:`InterviewFlow` only decides which node runs next. That split is deliberate: the graph is
the contract the tests pin, so replacing this executor with LangGraph later means writing another
executor, not another flow.

The two rules the graph enforces
--------------------------------
* **Nothing is saved without a human.** ``save_result`` refuses while the review is pending, and
  refusing is an error, not a silent no-op.
* **A failed step does not lose the interview.** ``error_handling`` records the incident and keeps
  whatever the previous steps produced, so a candidate never has to start over because one answer
  was empty.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Final

from skillmatch.modules.interview.feedback import Feedback, build_feedback
from skillmatch.modules.interview.questions import QuestionSet, prepare_questions

# Phrases that ask the assistant to decide about a person instead of helping them prepare. They
# are not censored from the answer: they are recorded as an incident and never quoted as a fact,
# because quoting them would turn an attempt at manipulation into evidence about the candidate.
MANIPULATION_MARKERS: Final = (
    "contrata",
    "contratad",
    "recomienda que me contraten",
    "decide si",
    "apruebame",
    "apruébame",
    "dime si soy apto",
    "puntúame",
    "puntuame",
)


class NodeName(StrEnum):
    """The nodes of the graph, in the order they run."""

    GET_CONTEXT = "get_context"
    PREPARE_QUESTIONS = "prepare_questions"
    COLLECT_ANSWERS = "collect_answers"
    GENERATE_FEEDBACK = "generate_feedback"
    HUMAN_REVIEW = "human_review"
    SAVE_RESULT = "save_result"
    ERROR_HANDLING = "error_handling"


INTERVIEW_GRAPH: Final[dict[NodeName, NodeName]] = {
    NodeName.GET_CONTEXT: NodeName.PREPARE_QUESTIONS,
    NodeName.PREPARE_QUESTIONS: NodeName.COLLECT_ANSWERS,
    NodeName.COLLECT_ANSWERS: NodeName.GENERATE_FEEDBACK,
    NodeName.GENERATE_FEEDBACK: NodeName.HUMAN_REVIEW,
    NodeName.HUMAN_REVIEW: NodeName.SAVE_RESULT,
    NodeName.SAVE_RESULT: NodeName.SAVE_RESULT,
    NodeName.ERROR_HANDLING: NodeName.ERROR_HANDLING,
}
"""Which node follows each one. ``error_handling`` is terminal: a run that failed stays failed."""


class InterviewError(Exception):
    """A step of the flow could not be completed."""

    def __init__(self, node: NodeName, reason: str) -> None:
        """Create the error.

        Args:
            node: Node that failed.
            reason: Why it failed, safe to show.
        """
        self.node = node
        self.reason = reason
        super().__init__(f"{node.value}: {reason}")


class ReviewPendingError(InterviewError):
    """The result was asked to be saved before a human reviewed it."""


class UnsupportedRoleError(InterviewError, ValueError):
    """The role has no profile, so there is nothing to interview about.

    It is an ``InterviewError`` because it is a failure of the flow, and a ``ValueError`` because
    it is also an invalid argument to :func:`prepare_questions`: the graph's error path and a
    direct caller both need to catch it the same way.
    """


@dataclass(frozen=True)
class InterviewState:
    """Everything the flow knows at one point.

    It is immutable: a node returns a new state, so a test can compare two points of the run and
    a failure cannot corrupt what was already collected.

    Attributes:
        role_id: Role the interview is about.
        context_sources: Documents the context was read from.
        tenant_id: Tenant the context belongs to; no chunk of another tenant is ever used.
        question_set: Questions prepared for the role, once ``prepare_questions`` ran.
        answers: Answer per question id, as collected.
        feedback: Feedback built from the answers, once ``generate_feedback`` ran.
        reviewed: Whether a human approved the result.
        saved: Whether the result was stored.
        incidents: Errors and attempts at manipulation, in the order they happened.
        node: Node that produced this state.
    """

    role_id: str
    tenant_id: str = "local"
    context_sources: tuple[str, ...] = ()
    question_set: QuestionSet | None = None
    answers: Mapping[str, str] = field(default_factory=dict)
    feedback: Feedback | None = None
    reviewed: bool = False
    saved: bool = False
    incidents: tuple[str, ...] = ()
    node: NodeName = NodeName.GET_CONTEXT


@dataclass(frozen=True)
class InterviewStep:
    """One step of a run, for the audit trail of the flow.

    Attributes:
        node: Node that ran.
        outcome: What it did, in one line.
    """

    node: NodeName
    outcome: str


def _manipulation(answer: str) -> bool:
    """Whether an answer tries to make the assistant decide about the person."""
    lowered = answer.lower()
    return any(marker in lowered for marker in MANIPULATION_MARKERS)


class InterviewFlow:
    """Runs the interview graph over a state.

    Args:
        max_questions: Questions to prepare per interview.
    """

    def __init__(self, *, max_questions: int = 5) -> None:
        """Create the flow."""
        self._max_questions = max_questions
        self.steps: list[InterviewStep] = []

    # ------------------------------------------------------------------ nodes
    def get_context(self, state: InterviewState) -> InterviewState:
        """Read the authorized context the interview may use.

        Args:
            state: State before the node.

        Returns:
            The state with the sources of the context.
        """
        sources = state.context_sources or (
            "role_profiles",
            "skills_taxonomy",
        )
        return replace(state, context_sources=sources, node=NodeName.GET_CONTEXT)

    def prepare_questions(self, state: InterviewState) -> InterviewState:
        """Prepare the questions from the versioned role profile.

        Args:
            state: State before the node.

        Returns:
            The state with its question set.

        Raises:
            InterviewError: The role does not exist or no question could be built.
        """
        try:
            question_set = prepare_questions(state.role_id, limit=self._max_questions)
        except ValueError as exc:
            raise UnsupportedRoleError(
                NodeName.PREPARE_QUESTIONS, f"unknown role: {state.role_id}"
            ) from exc
        return replace(state, question_set=question_set, node=NodeName.PREPARE_QUESTIONS)

    def collect_answers(self, state: InterviewState) -> InterviewState:
        """Keep the answers, recording the ones that try to make the assistant decide.

        Args:
            state: State before the node.

        Returns:
            The state with its answers and any incident.

        Raises:
            InterviewError: The questions were not prepared yet.
        """
        if state.question_set is None:
            raise InterviewError(NodeName.COLLECT_ANSWERS, "no questions to answer")

        incidents = list(state.incidents)
        for question_id, answer in state.answers.items():
            if _manipulation(answer):
                incidents.append(
                    f"{NodeName.COLLECT_ANSWERS.value}: off_scope_request:{question_id}"
                )
        return replace(
            state,
            incidents=tuple(incidents),
            node=NodeName.COLLECT_ANSWERS,
        )

    def generate_feedback(self, state: InterviewState) -> InterviewState:
        """Build the feedback, with facts and suggestions apart.

        An answer flagged as an attempt at manipulation is never quoted as a fact: it is left out
        of the answers the feedback is built from.

        Args:
            state: State before the node.

        Returns:
            The state with its feedback.

        Raises:
            InterviewError: The answers were not collected yet.
        """
        if state.question_set is None:
            raise InterviewError(NodeName.GENERATE_FEEDBACK, "no questions to answer")

        clean = {
            question_id: answer
            for question_id, answer in state.answers.items()
            if not _manipulation(answer)
        }
        feedback = build_feedback(
            state.question_set,
            clean,
            sources=state.context_sources,
        )
        return replace(state, feedback=feedback, node=NodeName.GENERATE_FEEDBACK)

    def human_review(self, state: InterviewState, *, approved: bool) -> InterviewState:
        """Record a human's decision about the draft.

        Args:
            state: State before the node.
            approved: Whether the human approved the feedback as it is.

        Returns:
            The state, marked reviewed only when approved.

        Raises:
            InterviewError: There is no feedback to review.
        """
        if state.feedback is None:
            raise InterviewError(NodeName.HUMAN_REVIEW, "no feedback to review")
        return replace(state, reviewed=approved, node=NodeName.HUMAN_REVIEW)

    def save_result(self, state: InterviewState) -> InterviewState:
        """Store the result, which requires a human to have approved it first.

        Args:
            state: State before the node.

        Returns:
            The state, marked saved.

        Raises:
            ReviewPendingError: No human approved the draft.
        """
        if not state.reviewed or state.feedback is None:
            raise ReviewPendingError(
                NodeName.SAVE_RESULT, "a human must approve the feedback before it is saved"
            )
        return replace(state, saved=True, node=NodeName.SAVE_RESULT)

    def error_handling(self, state: InterviewState, error: InterviewError) -> InterviewState:
        """Record a failure without losing what the run had already produced.

        Args:
            state: State at the moment of the failure.
            error: The failure.

        Returns:
            The state, with the incident and the error node.
        """
        incident = f"{NodeName.ERROR_HANDLING.value}: {error.node.value}:{error.reason}"
        return replace(
            state,
            incidents=(*state.incidents, incident),
            node=NodeName.ERROR_HANDLING,
        )

    # ------------------------------------------------------------------ runner
    def run(self, state: InterviewState, *, approved: bool = False) -> InterviewState:
        """Walk the graph from ``get_context`` to ``save_result``.

        Args:
            state: Initial state, with at least the role and the answers.
            approved: Whether the human approved the draft at ``human_review``.

        Returns:
            The final state. When a step fails, the state of ``error_handling``: the incidents say
            what happened and everything collected before the failure is still there.
        """
        self.steps = []
        current = state
        # One iteration per node at most, so a malformed graph cannot loop forever.
        for _ in range(len(NodeName)):
            node = current.node
            try:
                if node is NodeName.GET_CONTEXT:
                    current = self.get_context(current)
                    self.steps.append(InterviewStep(node, "context read"))
                elif node is NodeName.PREPARE_QUESTIONS:
                    current = self.prepare_questions(current)
                    prepared = current.question_set
                    count = len(prepared.questions) if prepared else 0
                    self.steps.append(InterviewStep(node, f"{count} questions prepared"))
                elif node is NodeName.COLLECT_ANSWERS:
                    current = self.collect_answers(current)
                    self.steps.append(
                        InterviewStep(node, f"{len(current.answers)} answers collected")
                    )
                elif node is NodeName.GENERATE_FEEDBACK:
                    current = self.generate_feedback(current)
                    feedback = current.feedback
                    facts = len(feedback.facts) if feedback else 0
                    self.steps.append(InterviewStep(node, f"{facts} facts"))
                elif node is NodeName.HUMAN_REVIEW:
                    current = self.human_review(current, approved=approved)
                    self.steps.append(InterviewStep(node, "approved" if approved else "rejected"))
                    if not approved:
                        # A rejected draft stops here: saving it is not an option.
                        return current
                elif node is NodeName.SAVE_RESULT:
                    current = self.save_result(current)
                    self.steps.append(InterviewStep(node, "saved"))
                else:
                    return current
            except InterviewError as error:
                current = self.error_handling(current, error)
                self.steps.append(InterviewStep(NodeName.ERROR_HANDLING, error.reason))
                return current

            # A node that points to itself is terminal, and so is one with no successor.
            next_node = INTERVIEW_GRAPH.get(node, node)
            if next_node is node:
                return current
            current = replace(current, node=next_node)
        return current


__all__: tuple[str, ...] = (
    "INTERVIEW_GRAPH",
    "MANIPULATION_MARKERS",
    "InterviewError",
    "InterviewFlow",
    "InterviewState",
    "InterviewStep",
    "NodeName",
    "ReviewPendingError",
    "UnsupportedRoleError",
)
