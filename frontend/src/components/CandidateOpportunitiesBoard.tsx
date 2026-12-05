import { useEffect, useMemo, useState } from 'react'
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
  const [matches, setMatches] = useState<VacancyMatchRead[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [workModeFilter, setWorkModeFilter] = useState<'all' | WorkMode>('all')
  const [interestedIds, setInterestedIds] = useState<number[]>([])
  const [interestsError, setInterestsError] = useState<string | null>(null)
  const [interestsLoaded, setInterestsLoaded] = useState(false)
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
      setInterestsLoaded(false)
      setInterestsError(null)

      if (!accessToken) {
        setError('Necesitas iniciar sesión para consultar tus vacantes.')
        setLoading(false)
        return
      }

      try {
        const [itemsResult, interestsResult] = await Promise.allSettled([
          fetcher({ accessToken }),
          listCandidateInterests(accessToken),
        ])
        if (!active) return

        if (itemsResult.status === 'fulfilled') {
          setMatches(itemsResult.value)
        } else {
          setError(
            itemsResult.reason instanceof Error
              ? itemsResult.reason.message
              : 'No se pudieron cargar las oportunidades',
          )
        }

        if (interestsResult.status === 'fulfilled') {
          setInterestedIds(
            interestsResult.value
              .filter((interest) => interest.state === 'active')
              .map((interest) => interest.vacancy_id),
          )
          setInterestsLoaded(true)
          setInterestsError(null)
        } else {
          setInterestsError(
            interestsResult.reason instanceof Error
              ? interestsResult.reason.message
              : 'No se pudo consultar el estado de tus intereses. Inténtalo de nuevo.',
          )
        }
      } catch (err: unknown) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : 'No se pudieron cargar las oportunidades',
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
  }, [accessToken, fetcher, reloadKey])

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
    if (!accessToken || !interestsLoaded || savingInterestId !== null || interestsError !== null) return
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
          <h2>Oportunidades disponibles</h2>
          <p className="muted">
            Revisa las vacantes y su evaluación explicable por requisitos.
            Marcar interés en esta vista no implica una decisión automática
            ni expone tus datos personales.
          </p>
        </div>

        <label className="field">
          <span>Modalidad</span>
          <select
            aria-label="Filtrar por modalidad"
            value={workModeFilter}
            onChange={(event) =>
              setWorkModeFilter(event.target.value as 'all' | WorkMode)
            }
          >
            <option value="all">Todas</option>
            <option value="remote">Remoto</option>
            <option value="hybrid">Híbrido</option>
            <option value="onsite">Presencial</option>
          </select>
        </label>
      </div>

      {statusFeedback && (
        <p role="status" className="info-card">
          {statusFeedback}
        </p>
      )}

      {interestsError && (
        <div role="alert" className="form-error">
          <p>
            No se ha podido verificar el estado de tus intereses: {interestsError}
          </p>
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => setReloadKey((k) => k + 1)}
          >
            Reintentar
          </button>
        </div>
      )}

      {loading && <p className="muted">Cargando oportunidades...</p>}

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
            No hay oportunidades disponibles con el filtro seleccionado.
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
                      disabled={!interestsLoaded || savingInterestId !== null}
                      onClick={() => void toggleInterest(vacancyId, vacancy.title)}
                    >
                      {savingInterestId === vacancyId
                        ? 'Guardando...'
                        : isInterested
                          ? 'Retirar interés'
                          : 'Expresar interés'}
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
              <p className="muted">La oferta seleccionada ya no está disponible.</p>
              <button type="button" className="btn btn--ghost" onClick={() => setExpandedId(null)}>← Volver a ofertas</button>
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
              <p className="muted"><strong>Ubicación:</strong> {vacancy.location}</p>
            )}

            <p className="muted">
              <strong>Requisitos esenciales:</strong>{' '}
              {vacancy.essential_skills.length > 0 ? vacancy.essential_skills.join(', ') : 'No especificados'}
            </p>

            {vacancy.desirable_skills.length > 0 && (
              <p className="muted">
                <strong>Deseables:</strong> {vacancy.desirable_skills.join(', ')}
              </p>
            )}

            <RequirementFitCard fitCard={match.fit_card} matchRun={match} />

            <details className="vacancy-chat-details">
              <summary>Preguntar sobre esta vacante</summary>
              <VacancyRagChat vacancyId={vacancyId} accessToken={accessToken} />
            </details>

            <div className="hero-actions">
              <button
                type="button"
                className={isInterested ? 'btn btn--ghost' : 'btn btn--primary'}
                aria-pressed={isInterested}
                disabled={!interestsLoaded || savingInterestId !== null}
                onClick={() => void toggleInterest(vacancyId, vacancy.title)}
              >
                {savingInterestId === vacancyId
                  ? 'Guardando...'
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