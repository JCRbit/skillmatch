import { useEffect, useMemo, useState } from 'react'
import { listCompanyVacancies } from '../api/vacancies'
import type { VacancyRecord, WorkMode } from '../types/vacancy'

interface CandidateOpportunitiesBoardProps {
  accessToken?: string | null
  fetcher?: (accessToken?: string | null) => Promise<VacancyRecord[]>
}

export function CandidateOpportunitiesBoard({
  accessToken,
  fetcher = listCompanyVacancies,
}: CandidateOpportunitiesBoardProps) {
  const [vacancies, setVacancies] = useState<VacancyRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [workModeFilter, setWorkModeFilter] = useState<'all' | WorkMode>('all')
  const [interestedIds, setInterestedIds] = useState<number[]>([])
  const [statusFeedback, setStatusFeedback] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    setError(null)

    fetcher(accessToken)
      .then((items) => {
        if (!active) return
        setVacancies(items.filter((item) => item.status === 'open' || item.status === 'draft'))
      })
      .catch((err: unknown) => {
        if (!active) return
        const message =
          err instanceof Error ? err.message : 'No se pudieron cargar las oportunidades'
        setError(message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [accessToken, fetcher])

  const filteredVacancies = useMemo(() => {
    if (workModeFilter === 'all') return vacancies
    return vacancies.filter((item) => item.work_mode === workModeFilter)
  }, [vacancies, workModeFilter])

  function toggleInterest(vacancy: VacancyRecord) {
    const isInterested = interestedIds.includes(vacancy.id)
    if (isInterested) {
      setInterestedIds((prev) => prev.filter((id) => id !== vacancy.id))
      setStatusFeedback(`Has retirado tu interés en "${vacancy.title}".`)
    } else {
      setInterestedIds((prev) => [...prev, vacancy.id])
      setStatusFeedback(
        `Has expresado tu interés en "${vacancy.title}". Tu contacto se mantiene protegido hasta interés mutuo verificado.`,
      )
    }
  }

  return (
    <div className="opportunities-section">
      <div className="opportunities-header">
        <div>
          <h2>Oportunidades disponibles</h2>
          <p className="muted">
            Revisa vacantes y requisitos de competencia. Expresar interés no implica decisión
            automática ni expone tus datos personales antes de un interés mutuo verificado.
          </p>
        </div>

        <label className="field">
          <span>Modalidad</span>
          <select
            aria-label="Filtrar por modalidad"
            value={workModeFilter}
            onChange={(event) => setWorkModeFilter(event.target.value as 'all' | WorkMode)}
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

      {loading && <p className="muted">Cargando oportunidades...</p>}

      {!loading && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
        </div>
      )}

      {!loading && !error && filteredVacancies.length === 0 && (
        <div className="info-card">
          <p className="muted">No hay oportunidades disponibles con el filtro seleccionado.</p>
        </div>
      )}

      {!loading && !error && filteredVacancies.length > 0 && (
        <div className="role-grid">
          {filteredVacancies.map((vacancy) => {
            const isInterested = interestedIds.includes(vacancy.id)
            return (
              <article key={vacancy.id} className="info-card">
                <p className="eyebrow">
                  {vacancy.seniority} · {vacancy.work_mode} · {vacancy.contract_type}
                </p>
                <h3>{vacancy.title}</h3>
                <p className="muted">{vacancy.description}</p>
                {vacancy.location && (
                  <p className="muted">
                    <strong>Ubicación:</strong> {vacancy.location}
                  </p>
                )}
                <p className="muted">
                  <strong>Requisitos esenciales:</strong>{' '}
                  {vacancy.essential_skills.length > 0
                    ? vacancy.essential_skills.join(', ')
                    : 'No especificados'}
                </p>
                {vacancy.desirable_skills.length > 0 && (
                  <p className="muted">
                    <strong>Deseables:</strong> {vacancy.desirable_skills.join(', ')}
                  </p>
                )}
                <div className="hero-actions">
                  <button
                    type="button"
                    className={isInterested ? 'btn btn--ghost' : 'btn btn--primary'}
                    aria-pressed={isInterested}
                    onClick={() => toggleInterest(vacancy)}
                  >
                    {isInterested ? 'Retirar interés' : 'Expresar interés'}
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}