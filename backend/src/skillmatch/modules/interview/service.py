"""Application service for the deterministic interview flow (A-05)."""

from skillmatch.modules.interview.flow import (
    InterviewState,
    LangGraphInterviewFlow,
    NodeName,
)
from skillmatch.modules.interview.questions import prepare_questions
from skillmatch.modules.interview.schemas import (
    InterviewFeedbackItemRead,
    InterviewFeedbackRead,
    InterviewPreparedRead,
    InterviewQuestionRead,
    InterviewResultRead,
)


class InterviewServiceError(ValueError):
    """Raised when an interview request cannot be processed."""


class InterviewService:
    """Prepare interviews and build feedback without persistence or an LLM."""

    def __init__(self) -> None:
        self._flow = LangGraphInterviewFlow()

    def prepare(self, role_id: str) -> InterviewPreparedRead:
        """Return the versioned questions for a supported role."""
        try:
            question_set = prepare_questions(role_id)
        except ValueError as exc:
            raise InterviewServiceError("El perfil de entrevista no existe.") from exc

        return InterviewPreparedRead(
            role_id=question_set.role_id,
            profile_version=question_set.profile_version,
            taxonomy_version=question_set.taxonomy_version,
            questions=tuple(
                InterviewQuestionRead(
                    question_id=question.question_id,
                    text=question.text,
                    skill=question.skill,
                    source=question.source,
                )
                for question in question_set.questions
            ),
        )

    def run(
        self,
        role_id: str,
        answers: dict[str, str],
        *,
        approved: bool = False,
    ) -> InterviewResultRead:
        """Build feedback and optionally record the candidate's explicit approval."""
        prepared = self.prepare(role_id)
        valid_question_ids = {question.question_id for question in prepared.questions}
        unknown_question_ids = set(answers) - valid_question_ids

        if unknown_question_ids:
            raise InterviewServiceError("Se han enviado respuestas para preguntas desconocidas.")

        state = InterviewState(role_id=role_id, answers=answers)
        result = self._flow.run(state, approved=approved)

        if result.node is NodeName.ERROR_HANDLING:
            raise InterviewServiceError("No se ha podido completar la entrevista.")

        if result.question_set is None or result.feedback is None:
            raise InterviewServiceError("El flujo no ha generado un resultado completo.")

        feedback = InterviewFeedbackRead(
            claims=tuple(
                InterviewFeedbackItemRead(
                    kind=item.kind.value,
                    text=item.text,
                    skill=item.skill,
                    evidence=item.evidence,
                    verified=item.verified,
                )
                for item in result.feedback.claims
            ),
            suggestions=tuple(
                InterviewFeedbackItemRead(
                    kind=item.kind.value,
                    text=item.text,
                    skill=item.skill,
                    evidence=item.evidence,
                    verified=item.verified,
                )
                for item in result.feedback.suggestions
            ),
            covered_skills=result.feedback.covered_skills,
            uncovered_skills=result.feedback.uncovered_skills,
            sources=result.feedback.sources,
        )

        return InterviewResultRead(
            role_id=result.question_set.role_id,
            profile_version=result.question_set.profile_version,
            taxonomy_version=result.question_set.taxonomy_version,
            questions=prepared.questions,
            feedback=feedback,
            reviewed=result.reviewed,
            result_accepted=result.result_accepted,
            incidents=result.incidents,
        )


__all__ = ["InterviewService", "InterviewServiceError"]
