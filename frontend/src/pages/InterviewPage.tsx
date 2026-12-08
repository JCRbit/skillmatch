import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { isUnauthorized } from '../api/http'
import {
  generateInterviewFeedback,
  prepareInterview,
  reviewInterviewFeedback,
  type InterviewPrepared,
  type InterviewResult,
} from '../api/interviews'
import { useAuth } from '../context/useAuth'

const ROLE_OPTIONS = [
  { value: 'backend', label: 'Backend Junior' },
  { value: 'frontend', label: 'Frontend Junior' },
  { value: 'qa_automation', label: 'QA Automation Junior' },
] as const

type InterviewStatus = 'idle' | 'prepared' | 'feedback' | 'reviewed'

export function InterviewPage() {
  const { t } = useTranslation('candidate')
  const { session, logout } = useAuth()
  const accessToken = session?.accessToken ?? null

  const [roleId, setRoleId] = useState<string>('backend')
  const [prepared, setPrepared] = useState<InterviewPrepared | null>(null)
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [result, setResult] = useState<InterviewResult | null>(null)
  const [status, setStatus] = useState<InterviewStatus>('idle')
  const [approved, setApproved] = useState<boolean | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handlePrepare() {
    if (!accessToken) return

    setIsSubmitting(true)
    setError(null)
    setResult(null)
    setAnswers({})
    setApproved(null)
    setStatus('idle')

    try {
      const response = await prepareInterview(accessToken, { role_id: roleId })
      setPrepared(response)
      setStatus('prepared')
    } catch (err) {
      if (isUnauthorized(err)) {
        logout()
      } else {
        setError(err instanceof Error ? err.message : t('interview.errors.prepare'))
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleGenerateFeedback(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!accessToken || !prepared) return

    setIsSubmitting(true)
    setError(null)

    try {
      const response = await generateInterviewFeedback(accessToken, {
        role_id: prepared.role_id,
        answers,
      })
      setResult(response)
      setStatus('feedback')
    } catch (err) {
      if (isUnauthorized(err)) {
        logout()
      } else {
        setError(err instanceof Error ? err.message : t('interview.errors.feedback'))
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleReview(approvedValue: boolean) {
    if (!accessToken || !prepared) return

    setIsSubmitting(true)
    setError(null)

    try {
      const response = await reviewInterviewFeedback(accessToken, {
        role_id: prepared.role_id,
        answers,
        approved: approvedValue,
      })
      setResult(response)
      setApproved(approvedValue)
      setStatus('reviewed')
    } catch (err) {
      if (isUnauthorized(err)) {
        logout()
      } else {
        setError(err instanceof Error ? err.message : t('interview.errors.review'))
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  if (!accessToken) return null

  return (
    <section className="dashboard-card">
      <p className="eyebrow">{t('interview.eyebrow')}</p>
      <p>
        <Link to="/talento">{t('interview.back')}</Link>
      </p>
      <h1>{t('interview.title')}</h1>
      <p className="lead">
        {t('interview.intro')}
        
      </p>

      <div className="info-card">
        <strong>{t('interview.aboutTitle')}</strong>
        <p>
          Las preguntas se preparan a partir de perfiles profesionales versionados.
          El flujo funciona sin un modelo de lenguaje externo.
        </p>
        <p>
          Las afirmaciones del feedback reflejan lo que has contado, pero no son
          evidencias verificadas ni decisiones de selección.
        </p>
        <p>
          La revisión humana se registra únicamente durante esta demostración;
          todavía no existe persistencia del resultado.
        </p>
      </div>

      <h2>{t('interview.prepareTitle')}</h2>
      <label className="field" htmlFor="interview-role">
        Perfil profesional
        <select
          id="interview-role"
          value={roleId}
          disabled={isSubmitting}
          onChange={(event) => {
            setRoleId(event.target.value)
            setPrepared(null)
            setResult(null)
            setAnswers({})
            setApproved(null)
            setStatus('idle')
          }}
        >
          {ROLE_OPTIONS.map((role) => (
            <option key={role.value} value={role.value}>
              {role.label}
            </option>
          ))}
        </select>
      </label>

      <button
        type="button"
        className="btn btn--primary"
        disabled={isSubmitting}
        onClick={() => void handlePrepare()}
      >
        {isSubmitting && status === 'idle' ? t('interview.preparing') : t('interview.prepare')}
      </button>

      {prepared && (
        <section className="interaction-panel" aria-labelledby="interview-questions-heading">
          <h2 id="interview-questions-heading">{t('interview.questionsTitle')}</h2>
          <p className="muted">
            Versión del perfil: {prepared.profile_version} · Versión de taxonomía:{' '}
            {prepared.taxonomy_version}
          </p>

          <form className="auth-form" onSubmit={handleGenerateFeedback}>
            {prepared.questions.map((question, index) => (
              <label className="field" key={question.question_id}>
                {index + 1}. {question.text}
                <span className="muted">
                  Competencia: {question.skill}
                </span>
                <textarea
                  rows={4}
                  value={answers[question.question_id] ?? ''}
                  disabled={isSubmitting || status === 'feedback' || status === 'reviewed'}
                  onChange={(event) =>
                    setAnswers((current) => ({
                      ...current,
                      [question.question_id]: event.target.value,
                    }))
                  }
                  placeholder="Describe tu experiencia o cómo abordarías esta situación…"
                />
              </label>
            ))}

            {status !== 'feedback' && status !== 'reviewed' && (
              <button
                type="submit"
                className="btn btn--primary"
                disabled={isSubmitting || prepared.questions.length === 0}
              >
                {isSubmitting ? 'Generando feedback…' : 'Enviar respuestas y generar feedback'}
              </button>
            )}
          </form>
        </section>
      )}

      {result && (
        <section className="interaction-panel" aria-labelledby="interview-feedback-heading">
          <h2 id="interview-feedback-heading">{t('interview.feedbackTitle')}</h2>

          <div className="info-card">
            <h3>{t('interview.claimsTitle')}</h3>
            {result.feedback.claims.length === 0 ? (
              <p className="muted">{t('interview.noClaims')}</p>
            ) : (
              <ul>
                {result.feedback.claims.map((claim, index) => (
                  <li key={`${claim.skill ?? 'claim'}-${index}`}>
                    <p>{claim.text}</p>
                    {claim.skill && <p className="muted">{t('interview.skill', { skill: claim.skill })}</p>}
                    <p className="muted">
                      {t('interview.evidence', { evidence: claim.evidence })}
                    </p>
                    <strong>
                      {claim.verified ? t('interview.verified') : t('interview.notVerified')}
                    </strong>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="info-card">
            <h3>{t('interview.suggestionsTitle')}</h3>
            {result.feedback.suggestions.length === 0 ? (
              <p className="muted">{t('interview.noSuggestions')}</p>
            ) : (
              <ul>
                {result.feedback.suggestions.map((suggestion, index) => (
                  <li key={`${suggestion.skill ?? 'suggestion'}-${index}`}>
                    <p>{suggestion.text}</p>
                    {suggestion.skill && (
                      <p className="muted">{t('interview.skill', { skill: suggestion.skill })}</p>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="info-card">
            <h3>{t('interview.summaryTitle')}</h3>
            <p>
              <strong>{t('interview.covered')}</strong>{' '}
              {result.feedback.covered_skills.join(', ') || t('interview.noneIdentified')}
            </p>
            <p>
              <strong>{t('interview.pending')}</strong>{' '}
              {result.feedback.uncovered_skills.join(', ') || t('interview.noneIdentified')}
            </p>
          </div>

          {status === 'feedback' && (
            <div>
              <h3>{t('interview.humanReview')}</h3>
              <p>
                Revisa el feedback antes de indicar si lo apruebas. Esta acción no
                supone una decisión de contratación.
              </p>
              <div className="hero-actions">
                <button
                  type="button"
                  className="btn btn--primary"
                  disabled={isSubmitting}
                  onClick={() => void handleReview(true)}
                >
                  Aprobar feedback
                </button>
                <button
                  type="button"
                  className="btn btn--secondary"
                  disabled={isSubmitting}
                  onClick={() => void handleReview(false)}
                >
                  No aprobar
                </button>
              </div>
            </div>
          )}

          {status === 'reviewed' && (
            <p className="form-success" role="status">
              {approved
                ? 'Has aprobado el feedback durante esta demostración.'
                : 'Has indicado que no apruebas el feedback.'}
              {' '}El resultado no se ha guardado de forma persistente.
            </p>
          )}
        </section>
      )}

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
    </section>
  )
}
