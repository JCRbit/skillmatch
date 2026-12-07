import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { getMyVacancyNextSteps, type NextStepsPlanRead, type FitState, type RequirementKind } from '../api/matching'

interface CandidateNextStepsPanelProps {
  vacancyId: number
  accessToken?: string | null
}

function kindLabel(kind: RequirementKind, t: (key: string) => string): string {
  return kind === 'essential_skill' ? t('candidate:nextSteps.kindEssential') : t('candidate:nextSteps.kindDesirable')
}

function stateLabel(state: FitState, t: (key: string) => string): string {
  switch (state) {
    case 'covered':
      return t('candidate:nextSteps.state.covered')
    case 'partial':
      return t('candidate:nextSteps.state.partial')
    case 'pending':
      return t('candidate:nextSteps.state.pending')
    case 'not_covered':
      return t('candidate:nextSteps.state.notCovered')
  }
}

function isAbortError(err: unknown): boolean {
  return err instanceof DOMException && err.name === 'AbortError'
}

export function CandidateNextStepsPanel({ vacancyId, accessToken }: CandidateNextStepsPanelProps) {
  const { t } = useTranslation(['candidate', 'common'])
  const [plan, setPlan] = useState<NextStepsPlanRead | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function load() {
      if (!accessToken) {
        setPlan(null)
        setError(t('candidate:nextSteps.errors.loginRequired'))
        setLoading(false)
        return
      }

      setLoading(true)
      setError(null)
      setPlan(null)

      try {
        const result = await getMyVacancyNextSteps(vacancyId, { accessToken }, controller.signal)
        if (!controller.signal.aborted) {
          setPlan(result)
        }
      } catch (err) {
        if (isAbortError(err) || controller.signal.aborted) return
        setError(err instanceof Error ? err.message : t('candidate:nextSteps.errors.loadPlan'))
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void load()
    return () => {
      controller.abort()
    }
  }, [vacancyId, accessToken, reloadKey, t])

  return (
    <section className="info-card" aria-labelledby={`next-steps-title-${vacancyId}`} aria-busy={loading}>
      <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', alignItems: 'flex-start', flexWrap: 'wrap' }}>
        <div>
          <h3 id={`next-steps-title-${vacancyId}`}>{t('candidate:nextSteps.title')}</h3>
          <p className="muted" style={{ marginBottom: 0 }}>
            {t('candidate:nextSteps.disclaimer')}
          </p>
        </div>
        <Link to="/talento/proyectos" className="btn btn--secondary">
          {t('candidate:nextSteps.addEvidence')}
        </Link>
      </div>

      {loading && <p className="muted" role="status">{t('candidate:nextSteps.loading')}</p>}

      {!loading && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
          <button type="button" className="btn btn--secondary" onClick={() => setReloadKey((k) => k + 1)}>
            {t('common:retry')}
          </button>
        </div>
      )}

      {!loading && !error && (!plan || plan.steps.length === 0) && (
        <p className="muted">{t('candidate:nextSteps.empty')}</p>
      )}

      {!loading && !error && plan && plan.steps.length > 0 && (
        <ol style={{ paddingLeft: '1.25rem', margin: 0, display: 'grid', gap: '0.75rem' }}>
          {plan.steps.map((step) => {
            const essential = step.requirement_kind === 'essential_skill'
            return (
              <li key={step.step_id} style={{ paddingLeft: '0.25rem' }}>
                <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap', marginBottom: '0.25rem' }}>
                  <span
                    style={{
                      fontSize: '0.75rem',
                      fontWeight: 700,
                      padding: '0.15rem 0.5rem',
                      borderRadius: '999px',
                      background: essential ? '#dbeafe' : '#f3f4f6',
                      color: essential ? '#1d4ed8' : '#374151',
                      border: `1px solid ${essential ? '#93c5fd' : '#d1d5db'}`,
                    }}
                  >
                    {kindLabel(step.requirement_kind, t)}
                  </span>
                  <span className="muted" style={{ fontSize: '0.85rem' }}>
                    {t('candidate:nextSteps.stateLabel')}: {stateLabel(step.previous_state, t)}
                  </span>
                </div>
                <p style={{ margin: 0 }}>
                  <strong>{step.action}</strong>
                </p>
                <p className="muted" style={{ margin: '0.25rem 0 0' }}>
                  <strong>{t('candidate:nextSteps.requirement')}:</strong> {step.requirement}
                </p>
                <p className="muted" style={{ margin: '0.25rem 0 0' }}>
                  <strong>{t('candidate:nextSteps.why')}:</strong> {step.rationale}
                </p>
                <p className="muted" style={{ margin: '0.25rem 0 0' }}>
                  <strong>{t('candidate:nextSteps.evidenceToGenerate')}:</strong> {step.evidence_to_generate}
                </p>
              </li>
            )
          })}
        </ol>
      )}
    </section>
  )
}
