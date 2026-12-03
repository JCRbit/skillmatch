import { useCallback, useEffect, useState } from 'react'
import {
  listCompanyInterests,
  listCompanyMatches,
  type InterestRecord,
  type MatchRecord,
} from '../api/interactions'
import { createCompanyVacancy } from '../api/vacancies'
import { CompanyCandidateDiscovery } from '../components/CompanyCandidateDiscovery'
import { CompanyMatchStatusPanel } from '../components/CompanyMatchStatusPanel'
import { VacancyForm } from '../components/VacancyForm'
import { useAuth } from '../context/useAuth'
import type { VacancyCreatePayload, VacancyRecord } from '../types/vacancy'

export function CompanyDashboardPage() {
  const { session } = useAuth()
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [createdVacancies, setCreatedVacancies] = useState<VacancyRecord[]>([])
  const [interestedCandidateIds, setInterestedCandidateIds] = useState<number[]>([])
  const [matches, setMatches] = useState<MatchRecord[]>([])
  const [interests, setInterests] = useState<InterestRecord[]>([])
  const [isLoadingRequests, setIsLoadingRequests] = useState(true)
  const [matchesError, setMatchesError] = useState<string | null>(null)

  const loadRequests = useCallback(async () => {
    if (!session?.accessToken) return
    setIsLoadingRequests(true)
    setMatchesError(null)
    try {
      const [companyMatches, companyInterests] = await Promise.all([
        listCompanyMatches(session.accessToken),
        listCompanyInterests(session.accessToken),
      ])
      setMatches(companyMatches)
      setInterests(companyInterests)
    } catch {
      setMatchesError('No se pudieron cargar las solicitudes. Inténtalo de nuevo.')
    } finally {
      setIsLoadingRequests(false)
    }
  }, [session?.accessToken])

  useEffect(() => {
    void loadRequests()
  }, [loadRequests])

  async function handleCreateVacancy(payload: VacancyCreatePayload) {
    setIsSubmitting(true)
    try {
      const created = await createCompanyVacancy(payload, session?.accessToken)
      setCreatedVacancies((prev) => [created, ...prev])
    } finally {
      setIsSubmitting(false)
    }
  }

  function handleToggleInterest(candidateId: number) {
    setInterestedCandidateIds((prev) =>
      prev.includes(candidateId) ? prev.filter((id) => id !== candidateId) : [...prev, candidateId],
    )
  }

  function handleWithdrawInterest(candidateId: number) {
    setInterestedCandidateIds((prev) => prev.filter((id) => id !== candidateId))
  }

  return (
    <section className="dashboard-card">
      <p className="eyebrow">Espacio protegido · Rol Empresa</p>
      <h1>Panel de Empresa</h1>
      <p className="lead">
        Sesión activa como <strong>{session?.email}</strong>. Publica vacantes, consulta perfiles seudonimizados bajo blind hiring y gestiona solicitudes con control de privacidad.
      </p>

      <h2>Publicar nueva vacante</h2>
      <VacancyForm onSubmitVacancy={handleCreateVacancy} isSubmitting={isSubmitting} />

      {createdVacancies.length > 0 && (
        <div className="info-card" aria-label="Vacantes publicadas en esta sesión">
          <h3>Vacantes creadas ({createdVacancies.length})</h3>
          <ul>
            {createdVacancies.map((vacancy) => (
              <li key={vacancy.id}>
                <strong>{vacancy.title}</strong> ({vacancy.seniority} · {vacancy.work_mode} · {vacancy.status})
              </li>
            ))}
          </ul>
        </div>
      )}

      <CompanyCandidateDiscovery
        accessToken={session?.accessToken}
        interestedIds={interestedCandidateIds}
        onToggleInterest={handleToggleInterest}
      />
      <CompanyMatchStatusPanel
        interestedCandidateIds={interestedCandidateIds}
        onWithdraw={handleWithdrawInterest}
      />

      <section className="interaction-panel" aria-labelledby="company-requests-heading">
        <h2 id="company-requests-heading">Solicitudes y matches</h2>
        <p>Los datos personales solo aparecen después de que el candidato autorice compartir su contacto.</p>
        {isLoadingRequests && <p role="status">Cargando solicitudes...</p>}
        {matchesError && (
          <div role="alert" className="form-error">
            <p>{matchesError}</p>
            <button type="button" className="btn btn--secondary" onClick={() => void loadRequests()}>
              Reintentar
            </button>
          </div>
        )}
        {!isLoadingRequests && !matchesError && (
          <p>Intereses expresados: {interests.filter((interest) => interest.state === 'active').length}</p>
        )}
        {!isLoadingRequests && !matchesError && matches.length === 0 && (
          <p className="muted">Aún no hay matches mutuos.</p>
        )}
        {matches.length > 0 && (
          <ul className="interaction-list">
            {matches.map((match) => (
              <li key={match.id} className="interaction-list__item">
                <strong>Solicitud para vacante #{match.vacancy_id}</strong>
                {match.state === 'closed' ? (
                  <p>Match cerrado.</p>
                ) : match.contact_released && match.contact ? (
                  <p>
                    Contacto autorizado: {match.contact.name} ·{' '}
                    <a href={`mailto:${match.contact.email}`}>{match.contact.email}</a>
                  </p>
                ) : (
                  <p>Interés mutuo — esperando autorización del candidato para compartir sus datos.</p>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </section>
  )
}
