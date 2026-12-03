"""The initial interview flow (A-03, FR-015, gap A).

What this module is
-------------------
A deterministic, inspectable state machine for the interview an assistant prepares for a
candidate: read the authorized context, prepare the questions, collect the answers, generate
feedback, ask a human to review it and only then save the result. Every step is a plain function
over an immutable state, so the same input always produces the same output and a test can walk
the whole flow without a network, a model or a database.

How it is orchestrated
----------------------
The graph is declared once, in :data:`INTERVIEW_GRAPH`, and it is run by LangGraph:
:class:`LangGraphInterviewFlow` builds the graph from that declaration and compiles it. The same
nodes are also runnable with a plain loop (:class:`InterviewFlow`), which is what the tests use as
a reference: both executors must walk the same nodes and return the same state. No model, no
network and no checkpointer are involved, so the CI runs the flow on every push.

The guarantees the issue asks for
---------------------------------
* **Claims and suggestions are separate.** Feedback is two lists, never one mixed paragraph: a
  ``claim`` quotes what the candidate said about themselves and is not presented as verified,
  and a ``suggestion`` is advice and is labelled as such.
* **Version and sources are recorded.** Every result carries the role profile version, the
  taxonomy version and the citations of the context it was built from.
* **No automatic decision.** The result is a draft until a human approves it, and there is no
  score, ranking or verdict anywhere in it.
* **Errors and manipulation have their own path.** An empty or off-topic answer, or one that
  tries to make the assistant decide, is recorded as an incident and never becomes a fact.
"""

from skillmatch.modules.interview.feedback import (
    CLAIM_ATTRIBUTION,
    CLAIM_VERIFICATION,
    Feedback,
    FeedbackItem,
)
from skillmatch.modules.interview.flow import (
    INTERVIEW_GRAPH,
    MANIPULATION_MARKERS,
    InterviewError,
    InterviewFlow,
    InterviewState,
    InterviewStep,
    LangGraphInterviewFlow,
    NodeName,
    ReviewPendingError,
    UnsupportedRoleError,
)
from skillmatch.modules.interview.questions import Question, QuestionSet, prepare_questions

__all__ = [
    "CLAIM_ATTRIBUTION",
    "CLAIM_VERIFICATION",
    "INTERVIEW_GRAPH",
    "MANIPULATION_MARKERS",
    "Feedback",
    "FeedbackItem",
    "InterviewError",
    "InterviewFlow",
    "InterviewState",
    "InterviewStep",
    "LangGraphInterviewFlow",
    "NodeName",
    "Question",
    "QuestionSet",
    "ReviewPendingError",
    "UnsupportedRoleError",
    "prepare_questions",
]
