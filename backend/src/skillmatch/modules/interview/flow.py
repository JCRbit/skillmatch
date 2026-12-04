"""The interview graph: six nodes, one error path, and a human before a result is accepted (A-03).

The graph
---------
``get_context`` → ``prepare_questions`` → ``collect_answers`` → ``generate_feedback`` →
``human_review`` → ``save_result``, with ``error_handling`` as the only branch out of any step.

Each node is a function from an immutable :class:`InterviewState` to a new one. The graph is
declared once, in :data:`INTERVIEW_GRAPH`, and :class:`InterviewFlow` runs it either with
LangGraph (:class:`LangGraphInterviewFlow`) or with a plain loop (:class:`InterviewFlow`). Both
executors call the same nodes and produce the same states: the nodes are the contract, and the
executor is replaceable.

The two rules the graph enforces
--------------------------------
* **No result is accepted without a human.** ``save_result`` refuses while the review is pending,
  and refusing is an error, not a silent no-op.
* **A failed step does not lose the interview.** ``error_handling`` records the incident and keeps
  whatever the previous steps produced, so a candidate never has to start over because one answer
  was empty.

What this module does not do
----------------------------
* **It does not persist anything.** ``save_result`` marks the result as accepted in memory; the
  table and its migration are a separate task, so nothing here survives the process.
* **It does not retrieve or authorize context.** ``get_context`` labels the sources the feedback
  cites from; it reads no document and enforces no access rule, and ``tenant_id`` is carried as
  information only, not as an isolation boundary.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from enum import StrEnum
from typing import Final

from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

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
    """The result was asked to be accepted before a human reviewed it."""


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
        tenant_id: Tenant the interview is filed under. Informational only: this flow reads no
            document and applies no access rule, so nothing is filtered by it here.
        context_labels: Labels of the sources the feedback cites. They are set from the role
            profile and the taxonomy the questions come from, not from a context retrieval, and
            they grant no access: a label says what a fact came from, not that it was authorized.
        question_set: Questions prepared for the role, once ``prepare_questions`` ran.
        answers: Answer per question id, as collected.
        feedback: Feedback built from the answers, once ``generate_feedback`` ran.
        reviewed: Whether a human approved the result.
        result_accepted: Whether the reviewed result was accepted. Nothing is persisted: the flag
            only says the flow let the result through.
        incidents: Errors and attempts at manipulation, in the order they happened.
        node: Node that produced this state.
    """

    role_id: str
    tenant_id: str = "local"
    context_labels: tuple[str, ...] = ()
    question_set: QuestionSet | None = None
    answers: Mapping[str, str] = field(default_factory=dict)
    feedback: Feedback | None = None
    reviewed: bool = False
    result_accepted: bool = False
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
    """Runs the interview graph over a state with a plain loop.

    It is the executor that needs no dependency, and the reference the LangGraph one is checked
    against: both must walk the same nodes and end in the same state.

    Args:
        max_questions: Questions to prepare per interview.
    """

    def __init__(self, *, max_questions: int = 5) -> None:
        """Create the flow."""
        self._max_questions = max_questions
        self.steps: list[InterviewStep] = []

    # ------------------------------------------------------------------ nodes
    def get_context(self, state: InterviewState) -> InterviewState:
        """Label the sources the interview will cite.

        This node retrieves nothing and authorizes nothing: it records the labels of the versioned
        documents the questions and the feedback come from, so the result can say what it is based
        on. Real context retrieval, and the access rule that would filter it, are not part of this
        task.

        Args:
            state: State before the node.

        Returns:
            The state with the source labels.
        """
        labels = state.context_labels or (
            "role_profiles",
            "skills_taxonomy",
        )
        return replace(state, context_labels=labels, node=NodeName.GET_CONTEXT)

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
        """Build the feedback, with the candidate's claims and the suggestions apart.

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
            sources=state.context_labels,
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
        """Accept the result, which requires a human to have approved it first.

        It does not persist anything: there is no table for an interview result yet, so the result
        lives only in the returned state. The node name is the one the issue and the graph use;
        what it does is gate the result on a human review, not write it.

        Args:
            state: State before the node.

        Returns:
            The state, marked as accepted.

        Raises:
            ReviewPendingError: No human approved the draft.
        """
        if not state.reviewed or state.feedback is None:
            raise ReviewPendingError(
                NodeName.SAVE_RESULT, "a human must approve the feedback before it is accepted"
            )
        return replace(state, result_accepted=True, node=NodeName.SAVE_RESULT)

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
                    self.steps.append(InterviewStep(node, "context labelled"))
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
                    claims = len(feedback.claims) if feedback else 0
                    self.steps.append(InterviewStep(node, f"{claims} claims"))
                elif node is NodeName.HUMAN_REVIEW:
                    current = self.human_review(current, approved=approved)
                    self.steps.append(InterviewStep(node, "approved" if approved else "rejected"))
                    if not approved:
                        # A rejected draft stops here: saving it is not an option.
                        return current
                elif node is NodeName.SAVE_RESULT:
                    current = self.save_result(current)
                    self.steps.append(InterviewStep(node, "result accepted"))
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


def _next_node(node: NodeName) -> NodeName | None:
    """Return the node that follows, or ``None`` when the graph ends here."""
    following = INTERVIEW_GRAPH.get(node, node)
    return None if following is node else following


class LangGraphInterviewFlow(InterviewFlow):
    """Runs the same interview graph with LangGraph.

    It is the same flow: it inherits the six nodes and the error path, so there is one
    implementation of each step and the two executors cannot drift apart. What LangGraph adds is
    the graph engine itself: the state is the LangGraph channel, the nodes are graph nodes, and
    the edges are declared once from :data:`INTERVIEW_GRAPH` instead of being walked by hand.

    No model, no network and no checkpointer are involved, so the run stays deterministic and the
    CI can execute it on every push.

    Args:
        max_questions: Questions to prepare per interview.
    """

    def __init__(self, *, max_questions: int = 5) -> None:
        """Create the flow and compile its graph."""
        super().__init__(max_questions=max_questions)
        self._graph: CompiledStateGraph[InterviewState, None, InterviewState, InterviewState] = (
            self._build_graph()
        )

    def _build_graph(
        self,
    ) -> CompiledStateGraph[InterviewState, None, InterviewState, InterviewState]:
        """Declare the graph from :data:`INTERVIEW_GRAPH` and compile it."""
        graph: StateGraph[InterviewState, None, InterviewState, InterviewState] = StateGraph(
            InterviewState
        )
        graph.add_node(NodeName.GET_CONTEXT.value, self._node_get_context)
        graph.add_node(NodeName.PREPARE_QUESTIONS.value, self._node_prepare_questions)
        graph.add_node(NodeName.COLLECT_ANSWERS.value, self._node_collect_answers)
        graph.add_node(NodeName.GENERATE_FEEDBACK.value, self._node_generate_feedback)
        graph.add_node(NodeName.HUMAN_REVIEW.value, self._node_human_review)
        graph.add_node(NodeName.SAVE_RESULT.value, self._node_save_result)
        graph.add_node(NodeName.ERROR_HANDLING.value, self._node_error_handling)

        graph.set_entry_point(NodeName.GET_CONTEXT.value)
        for node in (
            NodeName.GET_CONTEXT,
            NodeName.PREPARE_QUESTIONS,
            NodeName.COLLECT_ANSWERS,
            NodeName.GENERATE_FEEDBACK,
            NodeName.HUMAN_REVIEW,
            NodeName.SAVE_RESULT,
        ):
            self._add_step(graph, node)
        # ``error_handling`` is the only exit of a failure and ends the run: a failed step must not
        # carry on to the next one.
        graph.add_edge(NodeName.ERROR_HANDLING.value, END)
        return graph.compile()

    def _add_step(
        self,
        graph: StateGraph[InterviewState, None, InterviewState, InterviewState],
        node: NodeName,
    ) -> None:
        """Add one node with its edge, or its edge to ``error_handling`` when it can fail."""
        following = _next_node(node)
        if following is None:
            graph.add_edge(node.value, END)
            return
        # ``_route`` receives the state the node returned, so it reads the outcome from there.
        graph.add_conditional_edges(
            node.value,
            self._route,
            {
                NodeName.ERROR_HANDLING.value: NodeName.ERROR_HANDLING.value,
                following.value: following.value,
                END: END,
            },
        )

    def _route(self, state: InterviewState) -> str:
        """Return where the run goes after a node: the next node, or the error node on a failure.

        The state always carries the node that produced it, so the route is read from there: a
        node that failed left ``error_handling`` in the state and goes to the error node, and a
        node that succeeded goes to its successor in :data:`INTERVIEW_GRAPH`.
        """
        if state.node is NodeName.ERROR_HANDLING:
            return NodeName.ERROR_HANDLING.value

        if state.node is NodeName.HUMAN_REVIEW and not state.reviewed:
            return END

        return (_next_node(state.node) or state.node).value

    def _step(self, node: NodeName, outcome: str) -> None:
        """Record one step of the audit trail."""
        self.steps.append(InterviewStep(node, outcome))

    def _fail(self, state: InterviewState, error: InterviewError) -> InterviewState:
        """Record a failure and hand the state to ``error_handling``."""
        self._step(NodeName.ERROR_HANDLING, error.reason)
        return self.error_handling(state, error)

    # ------------------------------------------------------------ graph nodes
    def _node_get_context(self, state: InterviewState) -> InterviewState:
        """Run ``get_context``."""
        self._step(NodeName.GET_CONTEXT, "context labelled")
        return self.get_context(state)

    def _node_prepare_questions(self, state: InterviewState) -> InterviewState:
        """Run ``prepare_questions``, sending a failure to ``error_handling``."""
        try:
            prepared = self.prepare_questions(state)
        except InterviewError as error:
            return self._fail(state, error)
        question_set = prepared.question_set
        count = len(question_set.questions) if question_set else 0
        self._step(NodeName.PREPARE_QUESTIONS, f"{count} questions prepared")
        return prepared

    def _node_collect_answers(self, state: InterviewState) -> InterviewState:
        """Run ``collect_answers``, sending a failure to ``error_handling``."""
        try:
            collected = self.collect_answers(state)
        except InterviewError as error:
            return self._fail(state, error)
        self._step(NodeName.COLLECT_ANSWERS, f"{len(collected.answers)} answers collected")
        return collected

    def _node_generate_feedback(self, state: InterviewState) -> InterviewState:
        """Run ``generate_feedback``, sending a failure to ``error_handling``."""
        try:
            generated = self.generate_feedback(state)
        except InterviewError as error:
            return self._fail(state, error)
        feedback = generated.feedback
        claims = len(feedback.claims) if feedback else 0
        self._step(NodeName.GENERATE_FEEDBACK, f"{claims} claims")
        return generated

    def _node_human_review(self, state: InterviewState) -> InterviewState:
        """Run ``human_review`` with the decision the run was started with."""
        try:
            reviewed = self.human_review(state, approved=self._approved)
        except InterviewError as error:
            return self._fail(state, error)
        self._step(NodeName.HUMAN_REVIEW, "approved" if self._approved else "rejected")
        return reviewed

    def _node_save_result(self, state: InterviewState) -> InterviewState:
        """Run ``save_result``, sending a failure to ``error_handling``."""
        try:
            accepted = self.save_result(state)
        except InterviewError as error:
            return self._fail(state, error)
        self._step(NodeName.SAVE_RESULT, "result accepted")
        return accepted

    def _node_error_handling(self, state: InterviewState) -> InterviewState:
        """Terminal node: the failure is already recorded, so the state is returned as it is."""
        return state

    # ------------------------------------------------------------------ runner
    def run(self, state: InterviewState, *, approved: bool = False) -> InterviewState:
        """Walk the graph with LangGraph from ``get_context`` to ``save_result``.

        Args:
            state: Initial state, with at least the role and the answers.
            approved: Whether the human approved the draft at ``human_review``.

        Returns:
            The final state, the same one :meth:`InterviewFlow.run` returns for the same input.
        """
        self.steps = []
        self._approved = approved
        initial = replace(state, node=NodeName.GET_CONTEXT)
        final = self._graph.invoke(initial)
        # LangGraph hands the state back as the mapping its channels hold; the flow returns the
        # same immutable dataclass the plain executor returns, so both are interchangeable.
        return InterviewState(**final)


__all__: tuple[str, ...] = (
    "INTERVIEW_GRAPH",
    "MANIPULATION_MARKERS",
    "InterviewError",
    "InterviewFlow",
    "InterviewState",
    "InterviewStep",
    "LangGraphInterviewFlow",
    "NodeName",
    "ReviewPendingError",
    "UnsupportedRoleError",
)
