"""Pydantic schemas for the interview API (A-05)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InterviewRequest(BaseModel):
    """Candidate input used to prepare or run an interview."""

    model_config = ConfigDict(extra="forbid")

    role_id: str = Field(min_length=1, max_length=64)


class InterviewAnswersRequest(InterviewRequest):
    """Answers submitted for the questions prepared for a role."""

    answers: dict[str, str] = Field(default_factory=dict, max_length=5)


class InterviewReviewRequest(InterviewAnswersRequest):
    """Explicit human review action by the candidate."""

    approved: bool


class InterviewQuestionRead(BaseModel):
    """A question prepared from a versioned role profile."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    question_id: str
    text: str
    skill: str
    source: str


class InterviewFeedbackItemRead(BaseModel):
    """An attributed claim or an actionable suggestion."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["claim", "suggestion"]
    text: str
    skill: str | None
    evidence: str
    verified: bool


class InterviewFeedbackRead(BaseModel):
    """Structured feedback; claims are not verified facts."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    claims: tuple[InterviewFeedbackItemRead, ...]
    suggestions: tuple[InterviewFeedbackItemRead, ...]
    covered_skills: tuple[str, ...]
    uncovered_skills: tuple[str, ...]
    sources: tuple[str, ...]


class InterviewPreparedRead(BaseModel):
    """Questions and version metadata returned before answer collection."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    role_id: str
    profile_version: int
    taxonomy_version: int
    questions: tuple[InterviewQuestionRead, ...]


class InterviewResultRead(InterviewPreparedRead):
    """Feedback and review state returned by the interview flow."""

    feedback: InterviewFeedbackRead
    reviewed: bool
    result_accepted: bool
    incidents: tuple[str, ...]
