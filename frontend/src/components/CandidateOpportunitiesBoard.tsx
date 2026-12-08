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
import { CandidateNextStepsPanel } from './CandidateNextStepsPanel'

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
  const { t } = useTranslation(['candidate', 'common'])
  const [matches, setMatches] = useState<VacancyMatchRead[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [workModeFilter, setWorkModeFilter] = useState<'all' | WorkMode>('all')
  const [interestedIds, setInterestedIds] = useState<number[]>([])
  const [statusFeedback, setStatusFeedback] = useState<string | null>(null)
  const [savingInterestId, setSavingInterestId] = useState<number | null>(null)
  const [reloadKey, setReloadKey] = useState(0)
  const [expandedId, setExpandedId] = useState<number | null>(null)

  useEffect(() => {
    let active = true

    async function loadVacancies() {
      await Promise.resolve()
      if (!active) return

      setLoading(true)
      setError(null)

      if (!accessToken) {
        setError(t('candidate:opportunities.loginRequired'))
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
              : t('candidate:opportunities.loadError'),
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
        setStatusFeedback(`Has retirado tu interés en ${vacancyTitle}.`)
      } else {
        await createCandidateInterest(accessToken, vacancyId)
        setInterestedIds((previous) =>
          previous.includes(vacancyId) ? previous : [...previous, vacancyId],
        )
        setStatusFeedback(
          `Has expresado interés en ${vacancyTitle}. Tu contacto permanece privado hasta un match mutuo verificado en servidor.`,
        )
      }
    } catch (err: unknown) {
      setStatusFeedback(
        err instanceof Error
          ? err.message
          : 'No se pudo actualizar tu interés. Inténtalo de nuevo.',
      )
    } finally {
      setSavingInterestId(null)
    }
  }

  return (
    <div className="opportunities-section">
      <div className="opportunities-header">
        <div>
          <h2>{t('candidate:opportunities.title')}</h2>
          <p className="muted">{t('candidate:opportunities.intro')}</p>
        </div>

        <label className="field">
          <span>{t('candidate:opportunities.modality')}</span>
          <select
            aria-label={t('candidate:opportunities.filterAria')}
            value={workModeFilter}
            onChange={(event) =>
              setWorkModeFilter(event.target.value as 'all' | WorkMode)
            }
          >
            <option value="all">{t('candidate:opportunities.filterAll')}</option>
            <option value="remote">{t('candidate:opportunities.filterRemote')}</option>
            <option value="hybrid">{t('candidate:opportunities.filterHybrid')}</option>
            <option value="onsite">{t('candidate:opportunities.filterOnsite')}</option>
          </select>
        </label>
      </div>

      {statusFeedback && (
        <p role="status" className="info-card">
          {statusFeedback}
        </p>
      )}

      {loading && <p className="muted">{t('candidate:opportunities.loading')}</p>}

      {!loading && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => setReloadKey((k) => k + 1)}
          >
            Reintentar
          </button>
        </div>
      )}

      {!loading && !error && filteredMatches.length === 0 && (
        <div className="info-card">
          <p className="muted">
            {t('candidate:opportunities.empty')}
          </p>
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
                style={{ borderLeft: '4px solid #2563eb', padding: '1rem 1.25rem' }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', alignItems: 'flex-start', flexWrap: 'wrap' }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <p className="eyebrow">
                      {vacancy.seniority} · {vacancy.work_mode} · {vacancy.contract_type}
                    </p>
                    <h3 style={{ marginBottom: '0.25rem' }}>{vacancy.title}</h3>
                    <p className="muted" style={{ margin: 0 }}>
                      {vacancy.location ? `${vacancy.location} · ` : ''}
                      {coverage
                        ? `Evidencia: ${coverage.numerator}/${coverage.denominator} requisitos con evidencia`
                        : 'Encaje disponible'}
                    </p>
                  </div>
                  <div className="hero-actions" style={{ margin: 0 }}>
                    <button
                      type="button"
                      className="btn btn--secondary"
                      onClick={() => setExpandedId(vacancyId)}
                    >
                      Ver detalle
                    </button>
                    <button
                      type="button"
                      className={isInterested ? 'btn btn--ghost' : 'btn btn--primary'}
                      aria-pressed={isInterested}
                      disabled={savingInterestId === vacancyId}
                      onClick={() => void toggleInterest(vacancyId, vacancy.title)}
                    >
                      {savingInterestId === vacancyId
                        ? t('candidate:opportunities.saving')
                        : isInterested
                          ? t('candidate:opportunities.removeInterest')
                          : t('candidate:opportunities.interested')}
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
              <p className="muted">{t('candidate:opportunities.selectedMissing')}</p>
              <button type="button" className="btn btn--ghost" onClick={() => setExpandedId(null)}>{t('candidate:opportunities.backToOffers')}</button>
            </div>
          )
        }
        const { vacancy, match } = selected
        const vacancyId = vacancy.vacancy_id
        const isInterested = interestedIds.includes(vacancyId)
        return (
          <div className="info-card" style={{ borderLeft: '4px solid #2563eb', padding: '1rem 1.25rem' }}>
            <div className="hero-actions" style={{ marginTop: 0, marginBottom: '1rem' }}>
              <button type="button" className="btn btn--ghost" onClick={() => setExpandedId(null)}>
                ← Volver a ofertas
              </button>
            </div>

            <p className="eyebrow">
              {vacancy.seniority} · {vacancy.work_mode} · {vacancy.contract_type}
            </p>
            <h3>{vacancy.title}</h3>
            <p className="muted">{vacancy.description}</p>

            {vacancy.location && (
              <p className="muted"><strong>{t('candidate:opportunities.location')}</strong> {vacancy.location}</p>
            )}

            <p className="muted">
              <strong>{t('candidate:opportunities.essential')}</strong>{' '}
              {vacancy.essential_skills.length > 0 ? vacancy.essential_skills.join(', ') : t('candidate:opportunities.notSpecified')}
            </p>

            {vacancy.desirable_skills.length > 0 && (
              <p className="muted">
                <strong>{t('candidate:opportunities.desirable')}</strong> {vacancy.desirable_skills.join(', ')}
              </p>
            )}

            <RequirementFitCard fitCard={match.fit_card} matchRun={match} />

            <CandidateNextStepsPanel key={vacancyId} vacancyId={vacancyId} accessToken={accessToken} />

            <details className="vacancy-chat-details">
              <summary>{t('candidate:opportunities.askAbout')}</summary>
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
                  ? t('candidate:opportunities.saving')
                  : isInterested
                    ? 'Retirar interés'
                    : 'Expresar interés'}
              </button>
            </div>
          </div>
        )
      })()}
    </div>
  )
}
