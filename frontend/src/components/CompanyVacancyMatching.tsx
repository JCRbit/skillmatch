import { useEffect, useState } from 'react'
import { createCompanyInterest } from '../api/interactions'
import { listCandidatesForVacancy } from '../api/matching'
import type { CandidateMatchRead } from '../api/matching'
import { listCompanyVacancies } from '../api/vacancies'
import type { CompanyVacancyRead } from '../api/vacancies'
import { RequirementFitCard } from './RequirementFitCard'

interface CompanyVacancyMatchingProps {
  accessToken?: string | null
  refreshKey?: number
  onInterestChange?: () => void
}

export function CompanyVacancyMatching({
  accessToken,
  refreshKey = 0,
  onInterestChange,
}: CompanyVacancyMatchingProps) {
  const [vacancies, setVacancies] = useState<CompanyVacancyRead[]>([])
  const [selectedVacancyId, setSelectedVacancyId] = useState<number | null>(null)
  const [candidates, setCandidates] = useState<CandidateMatchRead[]>([])
  const [loadingVacancies, setLoadingVacancies] = useState(true)
  const [loadingCandidates, setLoadingCandidates] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedCandidateId, setSelectedCandidateId] = useState<number | null>(null)
  const [interestStates, setInterestStates] = useState<Record<number, 'active'>>({})
  const [pendingCandidateId, setPendingCandidateId] = useState<number | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  useEffect(() => {
    let active = true

    async function loadVacancies() {
      await Promise.resolve()
      if (!active) return

      setLoadingVacancies(true)
      setError(null)

      if (!accessToken) {
        setError('Necesitas iniciar sesión para consultar tus vacantes.')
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
              : 'No se pudieron cargar las vacantes de la empresa.',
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
  }, [accessToken, refreshKey])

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
              : 'No se pudieron cargar los candidatos y sus fichas de encaje.',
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
  }, [selectedVacancyId, accessToken])

  async function handleInterest(candidateId: number) {
    if (
      !accessToken ||
      selectedVacancyId === null ||
      pendingCandidateId !== null ||
      interestStates[candidateId] === 'active'
    ) {
      return
    }

    setPendingCandidateId(candidateId)
    setActionError(null)

    try {
      await createCompanyInterest(accessToken, selectedVacancyId, candidateId)

      setInterestStates((previous) => ({
        ...previous,
        [candidateId]: 'active',
      }))
      onInterestChange?.()
    } catch (err: unknown) {
      setActionError(
        err instanceof Error
          ? err.message
          : 'No se pudo expresar el interés. Inténtalo de nuevo.',
      )
    } finally {
      setPendingCandidateId(null)
    }
  }

  const openVacancies = vacancies.filter((vacancy) => vacancy.status === 'open')

  return (
    <section className="company-vacancy-matching" aria-labelledby="company-matching-heading">
      <h2 id="company-matching-heading">Encaje por requisitos de mis vacantes</h2>
      <p className="muted">
        Consulta la evaluación explicable de cada candidato para una vacante.
        Los perfiles se muestran seudonimizados y la evaluación no constituye
        una decisión automática de selección.
      </p>

      {loadingVacancies && <p role="status">Cargando tus vacantes...</p>}

      {!loadingVacancies && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
        </div>
      )}

      {!loadingVacancies && !error && vacancies.length === 0 && (
        <div className="info-card">
          <p className="muted">
            Todavía no tienes vacantes. Publica una para consultar sus fichas de encaje.
          </p>
        </div>
      )}

      {!loadingVacancies && !error && vacancies.length > 0 && (
        <>
          <label className="field">
            <span>Seleccionar vacante</span>
            <select
              aria-label="Seleccionar vacante para consultar encajes"
              disabled={pendingCandidateId !== null}
              value={selectedVacancyId ?? ''}
              onChange={(event) => {
                setSelectedVacancyId(
                  event.target.value ? Number(event.target.value) : null,
                )
                setSelectedCandidateId(null)
                setInterestStates({})
                setActionError(null)
              }}
            >
              <option value="">Selecciona una vacante abierta</option>
              {openVacancies.map((vacancy) => (
                <option key={vacancy.id} value={vacancy.id}>
                  {vacancy.title}
                </option>
              ))}
            </select>
          </label>

          {openVacancies.length === 0 && (
            <p className="muted">
              No tienes vacantes abiertas. Publica o abre una vacante para consultar candidatos.
            </p>
          )}
        </>
      )}

      {actionError && (
        <div role="alert" className="form-error">
          <p>{actionError}</p>
        </div>
      )}

      {loadingCandidates && <p role="status">Calculando y recuperando fichas de encaje...</p>}

      {!loadingCandidates && !error && selectedVacancyId !== null && candidates.length === 0 && (
        <div className="info-card">
          <p className="muted">
            No hay candidatos compartidos y visibles para esta vacante.
          </p>
        </div>
      )}

      {!loadingCandidates && !error && candidates.length > 0 && selectedCandidateId === null && (
        <div className="role-grid">
          {candidates.map(({ candidate_id, profile, match }) => {
            const coverage = match.fit_card?.evidence_coverage
            return (
              <article key={candidate_id} className="info-card" style={{ borderLeft: '4px solid #2563eb', padding: '1rem 1.25rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', alignItems: 'flex-start', flexWrap: 'wrap' }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <p className="eyebrow">Perfil seudonimizado #{candidate_id}</p>
                    <h3 style={{ marginBottom: '0.25rem' }}>{profile.display_name}</h3>
                    <p className="muted" style={{ margin: 0 }}>
                      {profile.city ? `${profile.city} · ` : ''}
                      {coverage
                        ? `Evidencia: ${coverage.numerator}/${coverage.denominator} requisitos con evidencia`
                        : 'Encaje disponible'}
                    </p>
                  </div>
                  <div className="hero-actions" style={{ margin: 0 }}>
                    <button type="button" className="btn btn--secondary" onClick={() => setSelectedCandidateId(candidate_id)}>
                      Ver detalle
                    </button>
                    <button
                      type="button"
                      className="btn btn--primary"
                      disabled={pendingCandidateId !== null || interestStates[candidate_id] === 'active'}
                      onClick={() => void handleInterest(candidate_id)}
                    >
                      {pendingCandidateId === candidate_id
                        ? 'Guardando...'
                        : interestStates[candidate_id] === 'active'
                          ? 'Interés expresado'
                          : 'Expresar interés'}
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
          <div className="info-card" style={{ borderLeft: '4px solid #2563eb', padding: '1rem 1.25rem' }}>
            <div className="hero-actions" style={{ marginTop: 0, marginBottom: '1rem' }}>
              <button type="button" className="btn btn--ghost" onClick={() => setSelectedCandidateId(null)}>
                ← Volver a candidatos
              </button>
              <button
                type="button"
                className="btn btn--primary"
                disabled={pendingCandidateId !== null || interestStates[candidate_id] === 'active'}
                onClick={() => void handleInterest(candidate_id)}
              >
                {pendingCandidateId === candidate_id
                  ? 'Guardando...'
                  : interestStates[candidate_id] === 'active'
                    ? 'Interés expresado'
                    : 'Expresar interés'}
              </button>
            </div>
            <p className="eyebrow">Perfil seudonimizado #{candidate_id}</p>
            <h3>{profile.display_name}</h3>
            {profile.summary && <p className="muted">{profile.summary}</p>}
            {profile.city && <p className="muted"><strong>Ubicación:</strong> {profile.city}</p>}
            {profile.languages && profile.languages.length > 0 && (
              <p className="muted"><strong>Idiomas:</strong> {profile.languages.join(', ')}</p>
            )}
            <div>
              <strong>Competencias compartidas:</strong>
              {profile.skills && profile.skills.length > 0 ? (
                <ul>
                  {profile.skills.map((skill) => (
                    <li key={`${skill.name}-${skill.level}`}>{skill.name} · {skill.level}</li>
                  ))}
                </ul>
              ) : (
                <p className="muted">Sin competencias compartidas.</p>
              )}
            </div>
            <RequirementFitCard fitCard={match.fit_card} matchRun={match} />
          </div>
        )
      })()}

      <p className="muted">
        Se muestran como máximo 20 candidatos por consulta. La cobertura de
        evidencia indica disponibilidad de evidencias para evaluar requisitos,
        no idoneidad ni probabilidad de contratación.
      </p>
    </section>
  )
}
