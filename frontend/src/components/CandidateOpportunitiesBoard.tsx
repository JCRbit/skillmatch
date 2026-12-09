import { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import {
  createCandidateInterest,
  listCandidateInterests,
  withdrawCandidateInterest,
} from '../api/interactions'
import { listVacanciesForCandidate } from '../api/matching'
import type { VacancyMatchRead } from '../api/matching'
import type { WorkMode } from '../types/vacancy'
import { RequirementFitCard } from './RequirementFitCard'
import { VacancyRagChat } from './VacancyRagChat'

interface CandidateOpportunitiesBoardProps {
  accessToken?: string | null
  fetcher?: (options: {
    accessToken?: string | null
  }) => Promise<VacancyMatchRead[]>
}

export function CandidateOpportunitiesBoard({
  accessToken,
  fetcher = listVacanciesForCandidate,
}: CandidateOpportunitiesBoardProps) {
  const { t } = useTranslation('candidate')
  const [matches, setMatches] = useState<VacancyMatchRead[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [workModeFilter, setWorkModeFilter] = useState<'all' | WorkMode>('all')
  const [interestedIds, setInterestedIds] = useState<number[]>([])
  const [statusFeedback, setStatusFeedback] = useState<string | null>(null)
  const [savingInterestId, setSavingInterestId] = useState<number | null>(null)
  const [reloadKey, setReloadKey] = useState(0)
  const [expandedId, setExpandedId] = useState<number | null>(null)

  const workModeLabel = (mode: string) => {
    if (mode === 'remote') return t('opportunities.filterRemote')
    if (mode === 'hybrid') return t('opportunities.filterHybrid')
    if (mode === 'onsite') return t('opportunities.filterOnsite')
    return t('opportunities.filterAll')
  }

  useEffect(() => {
    let active = true

    async function loadVacancies() {
      await Promise.resolve()
      if (!active) return

      setLoading(true)
      setError(null)

      if (!accessToken) {
        setError(t('opportunities.loginRequired'))
        setLoading(false)
        return
      }

      try {
        const [items, interests] = await Promise.all([
          fetcher({ accessToken }),
          listCandidateInterests(accessToken).catch(() => []),
        ])
        if (!active) return

        setMatches(items)
        setInterestedIds(
          interests
            .filter((interest) => interest.state === 'active')
            .map((interest) => interest.vacancy_id),
        )
      } catch (err: unknown) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : t('opportunities.loadError'),
          )
        }
      } finally {
        if (active) setLoading(false)
      }
    }

    void loadVacancies()

    return () => {
      active = false
    }
  }, [accessToken, fetcher, reloadKey, t])

  const filteredMatches = useMemo(
    () =>
      workModeFilter === 'all'
        ? matches
        : matches.filter(
            (item) => item.vacancy.work_mode === workModeFilter,
          ),
    [matches, workModeFilter],
  )

  async function toggleInterest(vacancyId: number, vacancyTitle: string) {
    if (!accessToken || savingInterestId !== null) return
    const isInterested = interestedIds.includes(vacancyId)

    setSavingInterestId(vacancyId)
    setStatusFeedback(null)

    try {
      if (isInterested) {
        await withdrawCandidateInterest(accessToken, vacancyId)
        setInterestedIds((previous) => previous.filter((id) => id !== vacancyId))
        setStatusFeedback(t('opportunities.interestWithdrawn', { title: vacancyTitle }))
      } else {
        await createCandidateInterest(accessToken, vacancyId)
        setInterestedIds((previous) =>
          previous.includes(vacancyId) ? previous : [...previous, vacancyId],
        )
        setStatusFeedback(t('opportunities.interestExpressed', { title: vacancyTitle }))
      }
    } catch (err: unknown) {
      setStatusFeedback(
        err instanceof Error
          ? err.message
          : t('opportunities.updateInterestError', { defaultValue: 'Could not update your interest. Please try again.' }),
      )
    } finally {
      setSavingInterestId(null)
    }
  }

  return (
    <div className="opportunities-section">
      <div className="opportunities-header">
        <div>
          <h2>{t('opportunities.title')}</h2>
          <p className="muted">{t('opportunities.intro')}</p>
        </div>

        <label className="field">
          <span>{t('opportunities.modality')}</span>
          <select
            aria-label={t('opportunities.filterAria')}
            value={workModeFilter}
            onChange={(event) =>
              setWorkModeFilter(event.target.value as 'all' | WorkMode)
            }
          >
            <option value="all">{t('opportunities.filterAll')}</option>
            <option value="remote">{t('opportunities.filterRemote')}</option>
            <option value="hybrid">{t('opportunities.filterHybrid')}</option>
            <option value="onsite">{t('opportunities.filterOnsite')}</option>
          </select>
        </label>
      </div>

      {statusFeedback && (
        <p role="status" aria-live="polite" className="info-card">
          {statusFeedback}
        </p>
      )}

      {loading && <p className="muted">{t('opportunities.loading')}</p>}

      {!loading && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => setReloadKey((k) => k + 1)}
          >
            {t('opportunities.retry', { defaultValue: 'Retry' })}
          </button>
        </div>
      )}

      {!loading && !error && filteredMatches.length === 0 && (
        <div className="info-card">
          <p className="muted">{t('opportunities.empty')}</p>
        </div>
      )}

      {!loading && !error && filteredMatches.length > 0 && !expandedId && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {filteredMatches.map(({ vacancy, match }) => {
            const vacancyId = vacancy.vacancy_id
            const isInterested = interestedIds.includes(vacancyId)
            const coverage = match.fit_card?.evidence_coverage

            return (
              <article
                key={vacancyId}
                className="info-card"
                style={{ borderLeft: '4px solid var(--c-primary)', padding: '1rem 1.25rem' }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', alignItems: 'flex-start', flexWrap: 'wrap' }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <p className="eyebrow">
                      {vacancy.seniority} ? {workModeLabel(vacancy.work_mode)} ? {vacancy.contract_type}
                    </p>
                    <h3 style={{ marginBottom: '0.25rem' }}>{vacancy.title}</h3>
                    <p className="muted" style={{ margin: 0 }}>
                      {vacancy.location ? `${vacancy.location} ? ` : ''}
                      {coverage
                        ? t('opportunities.evidenceCoverage', { defaultValue: 'Evidence: {{num}}/{{den}} requirements with evidence', num: coverage.numerator, den: coverage.denominator })
                        : t('opportunities.fitAvailable', { defaultValue: 'Fit available' })}
                    </p>
                  </div>
                  <div className="hero-actions" style={{ margin: 0 }}>
                    <button
                      type="button"
                      className="btn btn--secondary"
                      onClick={() => setExpandedId(vacancyId)}
                    >{t('opportunities.viewDetail', { defaultValue: 'View detail' })}</button>
                    <button
                      type="button"
                      className={isInterested ? 'btn btn--ghost' : 'btn btn--primary'}
                      aria-pressed={isInterested}
                      disabled={savingInterestId === vacancyId}
                      onClick={() => void toggleInterest(vacancyId, vacancy.title)}
                    >
                      {savingInterestId === vacancyId
                        ? t('opportunities.saving')
                        : isInterested
                          ? t('opportunities.removeInterest')
                          : t('opportunities.interested')}
                    </button>
                  </div>
                </div>
              </article>
            )
          })}
        </div>
      )}

      {!loading && !error && expandedId !== null && (() => {
        const selected = filteredMatches.find(({ vacancy }) => vacancy.vacancy_id === expandedId)
        if (!selected) {
          return (
            <div className="info-card">
              <p className="muted">{t('opportunities.selectedMissing')}</p>
              <button type="button" className="btn btn--ghost" onClick={() => setExpandedId(null)}>← {t('opportunities.backToOffers')}</button>
            </div>
          )
        }
        const { vacancy, match } = selected
        const vacancyId = vacancy.vacancy_id
        const isInterested = interestedIds.includes(vacancyId)
        return (
          <div className="info-card" style={{ borderLeft: '4px solid var(--c-primary)', padding: '1rem 1.25rem' }}>
            <div className="hero-actions" style={{ marginTop: 0, marginBottom: '1rem' }}>
              <button type="button" className="btn btn--ghost" onClick={() => setExpandedId(null)}>
                ← {t('opportunities.backToOffers')}
              </button>
            </div>

            <p className="eyebrow">
              {vacancy.seniority} ? {workModeLabel(vacancy.work_mode)} ? {vacancy.contract_type}
            </p>
            <h3>{vacancy.title}</h3>
            <p className="muted">{vacancy.description}</p>
            <p className="muted small" style={{ marginTop: '0.25rem' }}>
              {t('opportunities.contentLanguageNotice', { defaultValue: 'Vacancy content is shown as published by the company.' })}
            </p>

            {vacancy.location && (
              <p className="muted"><strong>{t('opportunities.location')}</strong> {vacancy.location}</p>
            )}

            <p className="muted">
              <strong>{t('opportunities.essential')}</strong>{' '}
              {vacancy.essential_skills.length > 0 ? vacancy.essential_skills.join(', ') : t('opportunities.notSpecified')}
            </p>

            {vacancy.desirable_skills.length > 0 && (
              <p className="muted">
                <strong>{t('opportunities.desirable')}</strong> {vacancy.desirable_skills.join(', ')}
              </p>
            )}

            <RequirementFitCard fitCard={match.fit_card} matchRun={match} />

            <details className="vacancy-chat-details">
              <summary>{t('opportunities.askAbout')}</summary>
              <VacancyRagChat vacancyId={vacancyId} accessToken={accessToken} />
            </details>

            <div className="hero-actions">
              <button
                type="button"
                className={isInterested ? 'btn btn--ghost' : 'btn btn--primary'}
                aria-pressed={isInterested}
                disabled={savingInterestId === vacancyId}
                onClick={() => void toggleInterest(vacancyId, vacancy.title)}
              >
                {savingInterestId === vacancyId
                  ? t('opportunities.saving')
                        : isInterested
                          ? t('opportunities.removeInterest')
                          : t('opportunities.interested')}
              </button>
            </div>
          </div>
        )
      })()}
    </div>
  )
}
