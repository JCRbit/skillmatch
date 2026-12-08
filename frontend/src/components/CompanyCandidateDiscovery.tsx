import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { fetchPseudonymizedCandidatesBatch } from '../api/pseudonymizedCandidates'
import type { PseudonymizedCandidateProfile } from '../types/pseudonymizedCandidate'

interface CompanyCandidateDiscoveryProps {
  accessToken?: string | null
  initialIds?: number[]
  interestedIds?: number[]
  onToggleInterest?: (candidateId: number) => void
  batchFetcher?: (
    ids: number[],
    accessToken?: string | null,
  ) => Promise<PseudonymizedCandidateProfile[]>
}

const DEFAULT_IDS = [1, 2, 3]

export function CompanyCandidateDiscovery({
  accessToken,
  initialIds = DEFAULT_IDS,
  interestedIds: controlledInterestedIds,
  onToggleInterest,
  batchFetcher = fetchPseudonymizedCandidatesBatch,
}: CompanyCandidateDiscoveryProps) {
  const { t } = useTranslation('company')
  const [profiles, setProfiles] = useState<PseudonymizedCandidateProfile[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [idInput, setIdInput] = useState(initialIds.join(', '))
  const [localInterestedIds, setLocalInterestedIds] = useState<number[]>([])
  const [statusMessage, setStatusMessage] = useState<string | null>(null)
  const interestedIds = onToggleInterest ? (controlledInterestedIds ?? []) : localInterestedIds

  useEffect(() => {
    let active = true
    // eslint-disable-next-line react-hooks/set-state-in-effect -- reset loading when query inputs change
    setLoading(true)
    void batchFetcher(initialIds, accessToken)
      .then((loaded) => {
        if (!active) return
        setError(null)
        setProfiles(loaded)
      })
      .catch((err: unknown) => {
        if (!active) return
        setError(err instanceof Error ? err.message : t('discovery.errorLoad'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [accessToken, batchFetcher, initialIds, t])

  function handleSearchSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const parsedIds = idInput
      .split(',')
      .map((part) => Number(part.trim()))
      .filter((num) => Number.isInteger(num) && num > 0)

    if (parsedIds.length === 0) {
      setProfiles([])
      return
    }

    setLoading(true)
    batchFetcher(parsedIds, accessToken)
      .then((loaded) => {
        setError(null)
        setProfiles(loaded)
        if (loaded.length === 0) {
          setStatusMessage(null)
        }
      })
      .catch((err: unknown) => {
        setError(
          err instanceof Error
            ? err.message
            : t('discovery.errorFallback'),
        )
      })
      .finally(() => {
        setLoading(false)
      })
  }

  function toggleInterest(candidateId: number) {
    if (onToggleInterest) {
      onToggleInterest(candidateId)
      return
    }
    const isInterested = localInterestedIds.includes(candidateId)
    if (isInterested) {
      setLocalInterestedIds((prev) => prev.filter((id) => id !== candidateId))
      setStatusMessage(t('discovery.feedbackWithdrawn', { id: candidateId }))
      return
    }

    setLocalInterestedIds((prev) => [...prev, candidateId])
    setStatusMessage(t('discovery.feedbackExpressed', { id: candidateId }))
  }

  // `interestedIds` already resolved above (controlled vs local)

  return (
    <section aria-label={t('discovery.aria')}>
      <h2>{t('discovery.title')}</h2>
      <p className="muted">
        {t('discovery.introBefore')} <strong>blind hiring</strong>{t('discovery.introAfter')}
      </p>
      <details className="vacancy-chat-details">
        <summary>{t('discovery.demoTitle')}</summary>
        <p className="muted">{t('discovery.demoDesc')}</p>
        <form className="auth-form" onSubmit={handleSearchSubmit}>
          <label className="field">
            <span>{t('discovery.idsLabel')}</span>
            <input
              type="text"
              aria-label={t('discovery.idAria')}
              value={idInput}
              onChange={(e) => setIdInput(e.target.value)}
            />
          </label>
          <div className="hero-actions">
            <button type="submit" className="btn btn--secondary">
              {t('discovery.search')}
            </button>
          </div>
        </form>
      </details>
      {statusMessage && (
        <p role="status" className="info-card">
          {statusMessage}
        </p>
      )}
      {loading && <p className="muted">{t('discovery.loading')}</p>}
      {!loading && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => {
              const parsedIds = idInput
                .split(',')
                .map((part) => Number(part.trim()))
                .filter((n) => Number.isInteger(n) && n > 0)
              setLoading(true)
              setError(null)
              void batchFetcher(parsedIds.length > 0 ? parsedIds : initialIds, accessToken)
                .then(setProfiles)
                .catch((err: unknown) =>
                  setError(err instanceof Error ? err.message : t('discovery.errorFallback')),
                )
                .finally(() => setLoading(false))
            }}
          >
            {t('discovery.retry')}
          </button>
        </div>
      )}
      {!loading && !error && profiles.length === 0 && (
        <div className="info-card">
          <p className="muted">{t('discovery.notFound')}</p>
        </div>
      )}
      {!loading && !error && profiles.length > 0 && (
        <div className="role-grid">
          {profiles.map((profile) => {
            const isInterested = interestedIds.includes(profile.candidate_id)
            return (
              <article key={profile.candidate_id} className="info-card">
                <p className="eyebrow">
                  {t('discovery.pseudonymized', { id: profile.candidate_id })}
                  {profile.seniority ? ` · ${profile.seniority}` : ''}
                </p>
                <h3>
                  {profile.role_track ?? t('discovery.technicalProfile', { id: profile.candidate_id })}
                </h3>
                {profile.summary && <p className="muted">{profile.summary}</p>}
                <p className="muted">
                  <strong>{t('discovery.skills')}</strong>{' '}
                  {profile.skills.length > 0 ? profile.skills.join(', ') : t('discovery.noSkills')}
                </p>
                <p className="muted">
                  <strong>{t('discovery.evidences')}</strong>{' '}
                  {profile.evidences.length > 0 ? profile.evidences.join(', ') : t('discovery.noEvidences')}
                </p>
                <div className="hero-actions">
                  <button
                    type="button"
                    className={isInterested ? 'btn btn--ghost' : 'btn btn--primary'}
                    aria-pressed={isInterested}
                    onClick={() => toggleInterest(profile.candidate_id)}
                  >
                    {isInterested ? t('discovery.withdrawInterest') : t('discovery.expressInterest')}
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}
