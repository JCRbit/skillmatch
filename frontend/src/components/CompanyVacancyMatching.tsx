import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { listCandidatesForVacancy } from '../api/matching'
import type { CandidateMatchRead } from '../api/matching'
import { listCompanyVacancies } from '../api/vacancies'
import type { CompanyVacancyRead } from '../api/vacancies'
import { RequirementFitCard } from './RequirementFitCard'

interface CompanyVacancyMatchingProps {
  accessToken?: string | null
  refreshKey?: number
}

export function CompanyVacancyMatching({
  accessToken,
  refreshKey = 0,
}: CompanyVacancyMatchingProps) {
  const { t } = useTranslation('matching')
  const [vacancies, setVacancies] = useState<CompanyVacancyRead[]>([])
  const [selectedVacancyId, setSelectedVacancyId] = useState<number | null>(null)
  const [candidates, setCandidates] = useState<CandidateMatchRead[]>([])
  const [loadingVacancies, setLoadingVacancies] = useState(true)
  const [loadingCandidates, setLoadingCandidates] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedCandidateId, setSelectedCandidateId] = useState<number | null>(null)

  useEffect(() => {
    let active = true

    async function loadVacancies() {
      await Promise.resolve()
      if (!active) return

      setLoadingVacancies(true)
      setError(null)

      if (!accessToken) {
        setError(t('companyVacancyMatching.needLogin'))
        setLoadingVacancies(false)
        return
      }

      try {
        const items = await listCompanyVacancies(accessToken)
        if (!active) return

        setVacancies(items)
        const firstOpen = items.find((vacancy) => vacancy.status === 'open')
        setSelectedVacancyId(firstOpen?.id ?? null)
      } catch (err: unknown) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : t('companyVacancyMatching.loadVacanciesError'),
          )
        }
      } finally {
        if (active) setLoadingVacancies(false)
      }
    }

    void loadVacancies()

    return () => {
      active = false
    }
  }, [accessToken, refreshKey, t])

  useEffect(() => {
    let active = true

    async function loadCandidates() {
      await Promise.resolve()
      if (!active) return

      if (selectedVacancyId === null || !accessToken) {
        setCandidates([])
        setLoadingCandidates(false)
        return
      }

      setLoadingCandidates(true)
      setError(null)

      try {
        const items = await listCandidatesForVacancy(
          selectedVacancyId,
          { accessToken },
          { offset: 0, limit: 20 },
        )
        if (active) setCandidates(items)
      } catch (err: unknown) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : t('companyVacancyMatching.loadCandidatesError'),
          )
        }
      } finally {
        if (active) setLoadingCandidates(false)
      }
    }

    void loadCandidates()

    return () => {
      active = false
    }
  }, [selectedVacancyId, accessToken, t])

  const openVacancies = vacancies.filter((vacancy) => vacancy.status === 'open')

  return (
    <section className="company-vacancy-matching" aria-labelledby="company-matching-heading">
      <h2 id="company-matching-heading">{t('companyVacancyMatching.title')}</h2>
      <p className="muted">{t('companyVacancyMatching.subtitle')}</p>

      {loadingVacancies && <p role="status">{t('companyVacancyMatching.loadingVacancies')}</p>}

      {!loadingVacancies && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
        </div>
      )}

      {!loadingVacancies && !error && vacancies.length === 0 && (
        <div className="info-card">
          <p className="muted">
            {t('companyVacancyMatching.noVacancies')}
          </p>
        </div>
      )}

      {!loadingVacancies && !error && vacancies.length > 0 && (
        <>
          <label className="field">
            <span>{t('companyVacancyMatching.selectVacancy')}</span>
            <select
              aria-label={t('companyVacancyMatching.selectVacancyAria')}
              value={selectedVacancyId ?? ''}
              onChange={(event) => {
                setSelectedVacancyId(
                  event.target.value ? Number(event.target.value) : null,
                )
                setSelectedCandidateId(null)
              }}
            >
              <option value="">{t('companyVacancyMatching.selectOpenPlaceholder')}</option>
              {openVacancies.map((vacancy) => (
                <option key={vacancy.id} value={vacancy.id}>
                  {vacancy.title}
                </option>
              ))}
            </select>
          </label>

          {openVacancies.length === 0 && (
            <p className="muted">
              {t('companyVacancyMatching.noOpenVacancies')}
            </p>
          )}
        </>
      )}

      {loadingCandidates && <p role="status">{t('companyVacancyMatching.loadingCandidates')}</p>}

      {!loadingCandidates && !error && selectedVacancyId !== null && candidates.length === 0 && (
        <div className="info-card">
          <p className="muted">
            {t('companyVacancyMatching.noCandidates')}
          </p>
        </div>
      )}

      {!loadingCandidates && !error && candidates.length > 0 && selectedCandidateId === null && (
        <div className="role-grid">
          {candidates.map(({ candidate_id, profile, match }) => {
            const coverage = match.fit_card?.evidence_coverage
            return (
              <article key={candidate_id} className="info-card" style={{ borderLeft: '4px solid var(--c-primary)', padding: '1rem 1.25rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', alignItems: 'flex-start', flexWrap: 'wrap' }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <p className="eyebrow">{t('companyVacancyMatching.pseudonymizedProfile', { id: candidate_id })}</p>
                    <h3 style={{ marginBottom: '0.25rem' }}>{profile.display_name}</h3>
                    <p className="muted" style={{ margin: 0 }}>
                      {profile.city ? `${profile.city} · ` : ''}
                      {coverage
                        ? t('companyVacancyMatching.evidenceSummary', { numerator: coverage.numerator, denominator: coverage.denominator })
                        : t('companyVacancyMatching.fitAvailable')}
                    </p>
                  </div>
                  <div className="hero-actions" style={{ margin: 0 }}>
                    <button type="button" className="btn btn--secondary" onClick={() => setSelectedCandidateId(candidate_id)}>
                      {t('companyVacancyMatching.viewDetail')}
                    </button>
                  </div>
                </div>
              </article>
            )
          })}
        </div>
      )}

      {!loadingCandidates && !error && candidates.length > 0 && selectedCandidateId !== null && (() => {
        const selected = candidates.find((c) => c.candidate_id === selectedCandidateId)
        if (!selected) return null
        const { candidate_id, profile, match } = selected
        return (
          <div className="info-card" style={{ borderLeft: '4px solid var(--c-primary)', padding: '1rem 1.25rem' }}>
            <div className="hero-actions" style={{ marginTop: 0, marginBottom: '1rem' }}>
              <button type="button" className="btn btn--ghost" onClick={() => setSelectedCandidateId(null)}>
                {t('companyVacancyMatching.backToCandidates')}
              </button>
            </div>
            <p className="eyebrow">{t('companyVacancyMatching.pseudonymizedProfile', { id: candidate_id })}</p>
            <h3>{profile.display_name}</h3>
            {profile.summary && <p className="muted">{profile.summary}</p>}
            {profile.city && <p className="muted"><strong>{t('companyVacancyMatching.location')}</strong> {profile.city}</p>}
            {profile.languages && profile.languages.length > 0 && (
              <p className="muted"><strong>{t('companyVacancyMatching.languages')}</strong> {profile.languages.join(', ')}</p>
            )}
            <div>
              <strong>{t('companyVacancyMatching.sharedSkills')}</strong>
              {profile.skills && profile.skills.length > 0 ? (
                <ul>
                  {profile.skills.map((skill) => (
                    <li key={`${skill.name}-${skill.level}`}>{skill.name} · {skill.level}</li>
                  ))}
                </ul>
              ) : (
                <p className="muted">{t('companyVacancyMatching.noSharedSkills')}</p>
              )}
            </div>
            <RequirementFitCard fitCard={match.fit_card} matchRun={match} />
          </div>
        )
      })()}

      <p className="muted">
        {t('companyVacancyMatching.footer')}
      </p>
    </section>
  )
}
