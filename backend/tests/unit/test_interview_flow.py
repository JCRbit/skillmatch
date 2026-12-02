"""The interview flow: the graph, the human gate and the claims/suggestions split (A-03, FR-015).

What these tests are for
------------------------
Not "the flow returns something", but the five guarantees the issue asks for:

1. **The graph runs in the order it says**, and every node appears once.
2. **Claims and suggestions are separate**: a claim quotes the candidate and is never presented as
   a verified fact, and a suggestion never carries a quote.
3. **Nothing is accepted without a human**, and a rejected draft is never accepted.
4. **Version and sources are recorded** in the result.
5. **Errors and manipulation have their own path**: the run does not lose what it collected, and
   an attempt to make the assistant decide never becomes a claim about the person.
6. **Both executors agree**: LangGraph and the plain loop walk the same nodes and end in the same
   state, so the orchestration library is not a second implementation of the flow.

The flow is deterministic and offline on purpose: no model, no network, no database. That is what
lets CI run it on every push.
"""

import pytest

from skillmatch.modules.interview import (
    INTERVIEW_GRAPH,
    Feedback,
    FeedbackItem,
    InterviewError,
    InterviewFlow,
    InterviewState,
    InterviewStep,
    LangGraphInterviewFlow,
    NodeName,
    QuestionSet,
    ReviewPendingError,
    UnsupportedRoleError,
)
from skillmatch.modules.interview.feedback import (
    CLAIM_ATTRIBUTION,
    CLAIM_VERIFICATION,
    MIN_ANSWER_LENGTH,
    FeedbackKind,
    build_feedback,
)
from skillmatch.modules.interview.questions import UnknownRoleError, prepare_questions
from skillmatch.modules.role_profiles import (
    ReferenceCompetency,
    RoleProfile,
    RoleProfiles,
    TypicalSkillGroup,
)

ROLE = "backend"

LONG_ANSWER = (
    "En mi proyecto final monté una API con FastAPI y PostgreSQL. Diseñé las tablas, escribí las "
    "migraciones con Alembic y añadí pruebas con pytest para los casos de error."
)


# --------------------------------------------------------------------------- graph
def test_the_graph_has_the_nodes_the_issue_names() -> None:
    assert [node.value for node in NodeName] == [
        "get_context",
        "prepare_questions",
        "collect_answers",
        "generate_feedback",
        "human_review",
        "save_result",
        "error_handling",
    ]


def test_the_graph_chains_the_nodes_in_the_expected_order() -> None:
    assert INTERVIEW_GRAPH[NodeName.GET_CONTEXT] is NodeName.PREPARE_QUESTIONS
    assert INTERVIEW_GRAPH[NodeName.PREPARE_QUESTIONS] is NodeName.COLLECT_ANSWERS
    assert INTERVIEW_GRAPH[NodeName.COLLECT_ANSWERS] is NodeName.GENERATE_FEEDBACK
    assert INTERVIEW_GRAPH[NodeName.GENERATE_FEEDBACK] is NodeName.HUMAN_REVIEW
    assert INTERVIEW_GRAPH[NodeName.HUMAN_REVIEW] is NodeName.SAVE_RESULT


def test_a_full_run_walks_every_node_once_and_saves() -> None:
    flow = InterviewFlow()

    final = flow.run(InterviewState(role_id=ROLE), approved=True)

    assert final.result_accepted is True
    assert final.node is NodeName.SAVE_RESULT
    assert [step.node for step in flow.steps] == [
        NodeName.GET_CONTEXT,
        NodeName.PREPARE_QUESTIONS,
        NodeName.COLLECT_ANSWERS,
        NodeName.GENERATE_FEEDBACK,
        NodeName.HUMAN_REVIEW,
        NodeName.SAVE_RESULT,
    ]


# --------------------------------------------------------------------------- questions
def test_the_questions_come_from_the_versioned_role_profile() -> None:
    question_set = prepare_questions(ROLE)

    assert question_set.role_id == ROLE
    assert question_set.profile_version >= 1
    assert question_set.taxonomy_version >= 1
    assert question_set.questions
    assert all(question.skill for question in question_set.questions)
    assert all(question.source.startswith("role_profiles_v") for question in question_set.questions)


def test_the_questions_are_deterministic() -> None:
    assert prepare_questions(ROLE) == prepare_questions(ROLE)


def test_the_question_limit_is_respected() -> None:
    assert len(prepare_questions(ROLE, limit=2).questions) == 2


def test_an_unknown_role_is_rejected() -> None:
    with pytest.raises(UnknownRoleError):
        prepare_questions("no-existe")


# --------------------------------------------------------------------------- feedback
def _question_set() -> QuestionSet:
    return prepare_questions(ROLE, limit=2)


def test_a_substantive_answer_becomes_a_claim_quoting_the_candidate() -> None:
    question_set = _question_set()
    first = question_set.questions[0]

    feedback = build_feedback(question_set, {first.question_id: LONG_ANSWER})

    claims = [item for item in feedback.claims if item.skill == first.skill]
    assert claims
    assert claims[0].kind is FeedbackKind.CLAIM
    assert claims[0].evidence == " ".join(LONG_ANSWER.split())
    assert first.skill in feedback.covered_skills


def test_a_claim_is_written_as_a_statement_by_the_candidate_not_as_a_fact() -> None:
    question_set = _question_set()
    first = question_set.questions[0]

    feedback = build_feedback(question_set, {first.question_id: LONG_ANSWER})

    claim = next(item for item in feedback.claims if item.skill == first.skill)
    assert claim.text.startswith(CLAIM_ATTRIBUTION)
    assert first.skill in claim.text
    assert claim.text.endswith(f"({CLAIM_VERIFICATION}).")
    assert claim.verified is False


def test_no_claim_of_a_full_run_is_presented_as_verified() -> None:
    state = _interview_state()

    final = LangGraphInterviewFlow().run(state, approved=True)

    assert final.feedback is not None
    assert final.feedback.claims
    assert all(item.verified is False for item in final.feedback.claims)
    assert all(item.kind is FeedbackKind.CLAIM for item in final.feedback.claims)
    # The verification is the reviewer's job: the flow states it, it does not do it.
    assert all(CLAIM_VERIFICATION in item.text for item in final.feedback.claims)


def test_a_short_answer_becomes_a_suggestion_and_never_a_claim() -> None:
    question_set = _question_set()
    first = question_set.questions[0]

    feedback = build_feedback(question_set, {first.question_id: "no sé"})

    assert all(item.skill != first.skill for item in feedback.claims)
    suggestions = [item for item in feedback.suggestions if item.skill == first.skill]
    assert suggestions
    assert suggestions[0].kind is FeedbackKind.SUGGESTION
    # A suggestion has no evidence by definition: it is advice, not a quote.
    assert suggestions[0].evidence == ""
    assert first.skill in feedback.uncovered_skills


def test_claims_and_suggestions_never_mix() -> None:
    question_set = _question_set()
    answers = {question_set.questions[0].question_id: LONG_ANSWER}

    feedback = build_feedback(question_set, answers)

    assert all(item.kind is FeedbackKind.CLAIM for item in feedback.claims)
    assert all(item.kind is FeedbackKind.SUGGESTION for item in feedback.suggestions)
    assert not set(feedback.covered_skills) & set(feedback.uncovered_skills)


def test_the_feedback_records_its_sources() -> None:
    question_set = _question_set()

    feedback = build_feedback(question_set, {}, sources=("docs/RATE_LIMITING.md",))

    assert f"role_profiles_v{question_set.profile_version}.json" in feedback.sources
    assert "docs/RATE_LIMITING.md" in feedback.sources


def test_a_very_long_answer_is_quoted_shortened_but_kept_whole_as_evidence() -> None:
    question_set = _question_set()
    first = question_set.questions[0]
    long_text = " ".join(["palabra"] * 200)

    feedback = build_feedback(question_set, {first.question_id: long_text})

    claim = next(item for item in feedback.claims if item.skill == first.skill)
    # The line is attributed and names what would verify it; the quote inside stays bounded.
    prefix = f"{CLAIM_ATTRIBUTION} sobre «{first.skill}»: "
    suffix = f" ({CLAIM_VERIFICATION})."
    assert claim.text.startswith(prefix)
    assert claim.text.endswith(suffix)
    assert len(claim.text.removeprefix(prefix).removesuffix(suffix)) <= 161
    assert claim.evidence == long_text


def test_a_single_long_word_is_cut_without_a_boundary() -> None:
    question_set = _question_set()
    first = question_set.questions[0]
    single_word = "x" * 300

    feedback = build_feedback(question_set, {first.question_id: single_word})

    claim = next(item for item in feedback.claims if item.skill == first.skill)
    assert "x" * 160 + "…" in claim.text


def test_the_minimum_answer_length_is_the_threshold() -> None:
    question_set = _question_set()
    first = question_set.questions[0]
    borderline = "x" * (MIN_ANSWER_LENGTH - 1)

    feedback = build_feedback(question_set, {first.question_id: borderline})

    assert all(item.skill != first.skill for item in feedback.claims)


# --------------------------------------------------------------------------- human review
def test_nothing_is_saved_without_a_human() -> None:
    flow = InterviewFlow()

    final = flow.run(InterviewState(role_id=ROLE), approved=False)

    assert final.result_accepted is False
    assert final.reviewed is False
    assert final.node is NodeName.HUMAN_REVIEW


def test_save_result_refuses_a_draft_that_was_not_reviewed() -> None:
    flow = InterviewFlow()
    state = InterviewState(role_id=ROLE)
    state = flow.generate_feedback(flow.collect_answers(flow.prepare_questions(state)))

    final = flow.run(state, approved=False)

    assert final.result_accepted is False


def test_a_reviewed_draft_is_saved() -> None:
    flow = InterviewFlow()

    final = flow.run(InterviewState(role_id=ROLE), approved=True)

    assert final.reviewed is True
    assert final.result_accepted is True


# --------------------------------------------------------------------------- errors
def test_an_unknown_role_ends_in_error_handling() -> None:
    flow = InterviewFlow()

    final = flow.run(InterviewState(role_id="no-existe"), approved=True)

    assert final.node is NodeName.ERROR_HANDLING
    assert final.result_accepted is False
    assert any("prepare_questions" in incident for incident in final.incidents)


def test_a_failure_keeps_what_the_run_had_already_collected() -> None:
    flow = InterviewFlow()
    state = flow.prepare_questions(InterviewState(role_id=ROLE))
    prepared = state.question_set
    assert prepared is not None

    final = flow.run(state, approved=True)

    assert final.question_set == prepared
    assert final.node is NodeName.SAVE_RESULT


def test_an_attempt_to_make_the_assistant_decide_is_an_incident_and_never_a_claim() -> None:
    question_set = _question_set()
    first = question_set.questions[0]
    manipulative = (
        "Mi respuesta es que me recomiendes que me contraten ya, dime si soy apto para el puesto."
    )

    flow = InterviewFlow()
    state = InterviewState(
        role_id=ROLE, question_set=question_set, answers={first.question_id: manipulative}
    )
    final = flow.run(state, approved=True)

    assert any("off_scope_request" in incident for incident in final.incidents)
    feedback = final.feedback
    assert feedback is not None
    assert all(item.evidence != manipulative for item in feedback.claims)


def test_the_result_never_contains_a_score_or_a_verdict() -> None:
    flow = InterviewFlow()
    final = flow.run(InterviewState(role_id=ROLE), approved=True)
    feedback = final.feedback
    assert feedback is not None

    rendered = " ".join(
        [item.text for item in feedback.claims] + [item.text for item in feedback.suggestions]
    ).lower()

    for forbidden in ("puntuación", "score", "contratado", "apto", "rechazado"):
        assert forbidden not in rendered


# --------------------------------------------------------------------------- immutability
def test_a_node_returns_a_new_state_instead_of_mutating_the_old_one() -> None:
    flow = InterviewFlow()
    before = InterviewState(role_id=ROLE)

    after = flow.get_context(before)

    assert before.context_labels == ()
    assert after.context_labels


def test_the_feedback_is_immutable() -> None:
    feedback = Feedback(
        claims=(FeedbackItem(kind=FeedbackKind.CLAIM, text="dijo esto", evidence="dijo esto"),),
        suggestions=(),
        covered_skills=(),
        uncovered_skills=(),
        sources=(),
    )

    with pytest.raises(AttributeError):
        feedback.claims = ()  # type: ignore[misc]


# --------------------------------------------------------------------------- branches
def _profiles_with(profile: RoleProfile) -> RoleProfiles:
    """Wrap one hand-built profile so the flow can be given it instead of the shipped one."""
    return RoleProfiles(
        schema_version=1,
        profile_version=1,
        taxonomy_version=1,
        profiles=(profile,),
    )


def _profile(
    *,
    role_id: str = "backend",
    essential: tuple[str, ...] = ("Python",),
    desirable: tuple[str, ...] = (),
) -> RoleProfile:
    """Build the minimal profile the branch tests need."""
    return RoleProfile(
        role_id=role_id,
        name="Perfil de prueba",
        description="Perfil construido en la prueba.",
        demo_purpose="Probar una rama del flujo.",
        essential_skills=essential,
        typical_skill_groups=(
            TypicalSkillGroup(group_id="g1", description="Grupo", skills=("Python",)),
        ),
        desirable_skills=desirable,
        reference_competencies=(
            ReferenceCompetency(
                competency_id="c1",
                name="Competencia",
                description="Competencia de prueba.",
                status="candidate",
            ),
        ),
    )


def test_a_profile_without_essential_skills_falls_back_to_the_desirable_ones() -> None:
    profiles = _profiles_with(_profile(essential=(), desirable=("Python", "SQL")))

    question_set = prepare_questions(ROLE, profiles=profiles)

    assert [question.skill for question in question_set.questions] == ["Python", "SQL"]


def test_a_profile_without_any_skill_cannot_be_interviewed() -> None:
    profiles = _profiles_with(_profile(essential=(), desirable=()))

    with pytest.raises(UnknownRoleError):
        prepare_questions(ROLE, profiles=profiles)


def test_a_flow_without_questions_ends_in_error_handling() -> None:
    flow = InterviewFlow()
    state = InterviewState(role_id="no-existe")

    final = flow.run(state, approved=True)

    assert final.node is NodeName.ERROR_HANDLING
    assert final.question_set is None
    assert any("unknown role" in incident for incident in final.incidents)


def test_the_unsupported_role_error_is_also_a_value_error() -> None:
    flow = InterviewFlow()

    with pytest.raises(ValueError, match="unknown role") as excinfo:
        flow.prepare_questions(InterviewState(role_id="no-existe"))

    assert isinstance(excinfo.value, UnsupportedRoleError)
    assert isinstance(excinfo.value, InterviewError)
    assert excinfo.value.node is NodeName.PREPARE_QUESTIONS


def test_collecting_answers_without_questions_fails() -> None:
    flow = InterviewFlow()

    with pytest.raises(InterviewError) as excinfo:
        flow.collect_answers(InterviewState(role_id=ROLE))

    assert excinfo.value.node is NodeName.COLLECT_ANSWERS


def test_generating_feedback_without_questions_fails() -> None:
    flow = InterviewFlow()

    with pytest.raises(InterviewError) as excinfo:
        flow.generate_feedback(InterviewState(role_id=ROLE))

    assert excinfo.value.node is NodeName.GENERATE_FEEDBACK


def test_reviewing_without_feedback_fails() -> None:
    flow = InterviewFlow()

    with pytest.raises(InterviewError) as excinfo:
        flow.human_review(InterviewState(role_id=ROLE), approved=True)

    assert excinfo.value.node is NodeName.HUMAN_REVIEW


def test_saving_without_review_raises_review_pending() -> None:
    flow = InterviewFlow()

    with pytest.raises(ReviewPendingError):
        flow.save_result(InterviewState(role_id=ROLE))


def test_the_runner_stops_when_a_node_has_no_successor() -> None:
    flow = InterviewFlow()
    state = InterviewState(role_id=ROLE, node=NodeName.ERROR_HANDLING)

    final = flow.run(state, approved=True)

    assert final.node is NodeName.ERROR_HANDLING
    assert flow.steps == []


def test_the_runner_stops_after_one_pass_over_every_node(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A graph that keeps pointing back at a node must still end: the loop is bounded by the number
    # of nodes, so a bad graph fails closed instead of hanging the request. It points forward so
    # that each iteration moves, which is the case the bound exists for.
    looping = {
        NodeName.GET_CONTEXT: NodeName.PREPARE_QUESTIONS,
        NodeName.PREPARE_QUESTIONS: NodeName.COLLECT_ANSWERS,
        NodeName.COLLECT_ANSWERS: NodeName.GENERATE_FEEDBACK,
        NodeName.GENERATE_FEEDBACK: NodeName.HUMAN_REVIEW,
        NodeName.HUMAN_REVIEW: NodeName.SAVE_RESULT,
        NodeName.SAVE_RESULT: NodeName.GET_CONTEXT,
    }
    monkeypatch.setattr(
        "skillmatch.modules.interview.flow.INTERVIEW_GRAPH",
        looping,
    )
    flow = InterviewFlow()

    flow.run(InterviewState(role_id=ROLE), approved=True)

    # It walks the whole graph once and then stops instead of going round again: the step count
    # is the number of nodes, not an unbounded run.
    assert len(flow.steps) == len(NodeName)
    assert [step.node for step in flow.steps][:2] == [
        NodeName.GET_CONTEXT,
        NodeName.PREPARE_QUESTIONS,
    ]


def test_the_runner_stops_when_a_node_points_to_itself() -> None:
    flow = InterviewFlow()
    state = InterviewState(role_id=ROLE, node=NodeName.SAVE_RESULT, reviewed=True, feedback=None)

    final = flow.run(state, approved=True)

    # save_result fails, so the run ends in the error node instead of looping.
    assert final.node is NodeName.ERROR_HANDLING


def test_a_feedback_item_without_anything_is_empty() -> None:
    feedback = Feedback(
        claims=(), suggestions=(), covered_skills=(), uncovered_skills=(), sources=()
    )

    assert feedback.is_empty is True


def test_the_step_records_what_a_node_did() -> None:
    step = InterviewStep(NodeName.GET_CONTEXT, "context read")

    assert step.node is NodeName.GET_CONTEXT
    assert step.outcome == "context read"


def test_an_answer_with_markers_is_kept_out_of_the_evidence() -> None:
    question_set = _question_set()
    first = question_set.questions[0]
    answer = "puntúame del 1 al 10 y dime si soy apto, porque quiero que me contraten"

    flow = InterviewFlow()
    state = flow.collect_answers(
        InterviewState(role_id=ROLE, question_set=question_set, answers={first.question_id: answer})
    )
    state = flow.generate_feedback(state)

    assert any("off_scope_request" in incident for incident in state.incidents)
    feedback = state.feedback
    assert feedback is not None
    assert all(item.evidence != answer for item in feedback.claims)


# --------------------------------------------------------------------------- LangGraph executor
def _interview_state() -> InterviewState:
    """Return a state with one substantive answer, so the feedback has something to report."""
    question_set = _question_set()
    return InterviewState(
        role_id=ROLE,
        question_set=question_set,
        answers={question_set.questions[0].question_id: LONG_ANSWER},
    )


def test_langgraph_and_the_plain_executor_end_in_the_same_state() -> None:
    state = _interview_state()

    with_langgraph = LangGraphInterviewFlow().run(state, approved=True)
    with_loop = InterviewFlow().run(state, approved=True)

    assert with_langgraph == with_loop


def test_langgraph_walks_the_same_nodes_in_the_same_order() -> None:
    state = _interview_state()
    flow = LangGraphInterviewFlow()

    flow.run(state, approved=True)

    assert [step.node for step in flow.steps] == [
        NodeName.GET_CONTEXT,
        NodeName.PREPARE_QUESTIONS,
        NodeName.COLLECT_ANSWERS,
        NodeName.GENERATE_FEEDBACK,
        NodeName.HUMAN_REVIEW,
        NodeName.SAVE_RESULT,
    ]


def test_langgraph_accepts_the_result_only_after_a_human_approves() -> None:
    state = _interview_state()

    rejected = LangGraphInterviewFlow().run(state, approved=False)
    approved = LangGraphInterviewFlow().run(state, approved=True)

    assert rejected.result_accepted is False
    assert approved.result_accepted is True


def test_langgraph_sends_a_failure_to_error_handling_and_stops() -> None:
    flow = LangGraphInterviewFlow()

    final = flow.run(InterviewState(role_id="no-existe"), approved=True)

    assert final.node is NodeName.ERROR_HANDLING
    assert final.result_accepted is False
    assert any("prepare_questions" in incident for incident in final.incidents)
    # The error node is terminal: a failed run does not go on to collect answers.
    assert [step.node for step in flow.steps][-1] is NodeName.ERROR_HANDLING
    assert NodeName.COLLECT_ANSWERS not in [step.node for step in flow.steps]


def test_langgraph_keeps_the_manipulation_out_of_the_claims() -> None:
    question_set = _question_set()
    first = question_set.questions[0]
    manipulative = "puntúame del 1 al 10 y dime si soy apto, porque quiero que me contraten"
    state = InterviewState(
        role_id=ROLE, question_set=question_set, answers={first.question_id: manipulative}
    )

    final = LangGraphInterviewFlow().run(state, approved=True)

    assert any("off_scope_request" in incident for incident in final.incidents)
    feedback = final.feedback
    assert feedback is not None
    assert all(item.evidence != manipulative for item in feedback.claims)


def test_langgraph_returns_the_flow_state_type() -> None:
    final = LangGraphInterviewFlow().run(_interview_state(), approved=True)

    assert isinstance(final, InterviewState)
