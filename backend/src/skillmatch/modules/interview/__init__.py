"""The initial interview flow (A-03, FR-015, gap A).

What this module is
-------------------
A deterministic, inspectable state machine for the interview an assistant prepares for a
candidate: read the authorized context, prepare the questions, collect the answers, generate
feedback, ask a human to review it and only then save the result. Every step is a plain function
over an immutable state, so the same input always produces the same output and a test can walk
the whole flow without a network, a model or a database.

Why not LangGraph yet
---------------------
The issue names LangGraph as the orchestration library. The flow is implemented here as the same
graph of nodes, with the same names and the same order, and the reason for not depending on
LangGraph in this task is written down in ``docs/INTERVIEW_AGENT_FLOW.md``: the repository does
not depend on it, the flow must run in CI without credentials, and the nodes are the contract. The
graph is what the tests pin; the library can replace the executor later without touching a node.

The guarantees the issue asks for
---------------------------------
* **Facts and suggestions are separate.** Feedback is two lists, never one mixed paragraph: a
  ``fact`` quotes what the candidate actually said, a ``suggestion`` is advice and is labelled as
  such.
* **Version and sources are recorded.** Every result carries the role profile version, the
  taxonomy version and the citations of the context it was built from.
* **No automatic decision.** The result is a draft until a human approves it, and there is no
  score, ranking or verdict anywhere in it.
* **Errors and manipulation have their own path.** An empty or off-topic answer, or one that
  tries to make the assistant decide, is recorded as an incident and never becomes a fact.
"""

from skillmatch.modules.interview.feedback import Feedback, FeedbackItem
from skillmatch.modules.interview.flow import (
    INTERVIEW_GRAPH,
    InterviewError,
    InterviewFlow,
    InterviewState,
    InterviewStep,
    NodeName,
    ReviewPendingError,
    UnsupportedRoleError,
)
from skillmatch.modules.interview.questions import Question, QuestionSet

__all__ = [
    "INTERVIEW_GRAPH",
    "Feedback",
    "FeedbackItem",
    "InterviewError",
    "InterviewFlow",
    "InterviewState",
    "InterviewStep",
    "NodeName",
    "Question",
    "QuestionSet",
    "ReviewPendingError",
    "UnsupportedRoleError",
]
