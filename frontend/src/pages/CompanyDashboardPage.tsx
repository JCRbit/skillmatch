import { useEffect, useState, type FormEvent } from 'react'
import {
  createMyCompany,
  getMyCompany,
  type CompanyRecord,
} from '../api/companies'
import {
  listCompanyInterests,
  listCompanyMatches,
  type InterestRecord,
  type MatchRecord,
} from '../api/interactions'
import { createCompanyVacancy } from '../api/vacancies'
import { CompanyCandidateDiscovery } from '../components/CompanyCandidateDiscovery'
import { CompanyMatchStatusPanel } from '../components/CompanyMatchStatusPanel'
import { CompanyVacancyMatching } from '../components/CompanyVacancyMatching'
import { VacancyForm } from '../components/VacancyForm'
import { useAuth } from '../context/useAuth'
import type { VacancyCreatePayload, VacancyRecord } from '../types/vacancy'

export function CompanyDashboardPage() {
  const { session } = useAuth()
  const [company, setCompany] = useState<CompanyRecord | null>(null)
  const [isLoadingCompany, setIsLoadingCompany] = useState(true)
  const [companyError, setCompanyError] = useState<string | null>(null)
  const [companySuccess, setCompanySuccess] = useState<string | null>(null)
  const [isSavingCompany, setIsSavingCompany] = useState(false)
  const [companyName, setCompanyName] = useState('')
  const [companyDescription, setCompanyDescription] = useState('')
  const [companyWebsite, setCompanyWebsite] = useState('')
  const [companyLocation, setCompanyLocation] = useState('')

  const [isSubmitting, setIsSubmitting] = useState(false)
  const [createdVacancies, setCreatedVacancies] = useState<VacancyRecord[]>([])
  const [interestedCandidateIds, setInterestedCandidateIds] = useState<number[]>([])
  const [matches, setMatches] = useState<MatchRecord[]>([])
  const [interests, setInterests] = useState<InterestRecord[]>([])
  const [isLoadingRequests, setIsLoadingRequests] = useState(false)
  const [matchesError, setMatchesError] = useState<string | null>(null)

  const accessToken = session?.accessToken
  const [requestsRefreshKey, setRequestsRefreshKey] = useState(0)

  useEffect(() => {
    if (!accessToken) return
    let active = true
    async function loadCompany() {
      try {
        const result = await getMyCompany(accessToken)
        if (active) {
          setCompany(result)
          setCompanyError(null)
        }
      } catch (err) {
        if (active) {
          setCompanyError(err instanceof Error ? err.message : 'No se pudo cargar el perfil de empresa.')
        }
      } finally {
        if (active) setIsLoadingCompany(false)
      }
    }
    void loadCompany()
    return () => {
      active = false
    }
  }, [accessToken])

  useEffect(() => {
    if (!company || !accessToken) {
      return
    }
    let active = true
    async function loadRequests() {
      try {
        const [companyMatches, companyInterests] = await Promise.all([
          listCompanyMatches(accessToken),
          listCompanyInterests(accessToken),
        ])
        if (active) {
          setMatches(companyMatches)
          setInterests(companyInterests)
          setMatchesError(null)
        }
      } catch {
        if (active) setMatchesError('No se pudieron cargar las solicitudes. Inténtalo de nuevo.')
      } finally {
        if (active) setIsLoadingRequests(false)
      }
    }
    void loadRequests()
    return () => {
      active = false
    }
  }, [company, accessToken, requestsRefreshKey])

  async function handleCreateCompany(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setCompanyError(null)
    setCompanySuccess(null)
    if (!companyName.trim()) {
      setCompanyError('El nombre de la empresa es obligatorio.')
      return
    }
    setIsSavingCompany(true)
    try {
      const created = await createMyCompany({
        name: companyName.trim(),
        description: companyDescription.trim() || null,
        website: companyWebsite.trim() || null,
        location: companyLocation.trim() || null,
      }, session?.accessToken)
      setCompany(created)
      setCompanySuccess('Perfil de empresa creado correctamente.')
    } catch (err) {
      setCompanyError(err instanceof Error ? err.message : 'No se pudo crear el perfil de empresa.')
    } finally {
      setIsSavingCompany(false)
    }
  }

  async function handleCreateVacancy(payload: VacancyCreatePayload) {
    if (!company) {
      throw new Error('Crea primero el perfil de empresa antes de publicar una vacante.')
    }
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
      <p className="eyebrow">Espacio protegido ? Rol Empresa</p>
      <h1>Panel de Empresa</h1>
      <p className="lead">
        Sesión activa como <strong>{session?.email}</strong>. Crea tu perfil de empresa, publica vacantes y gestiona solicitudes con control de privacidad.
      </p>

      <section className="info-card" aria-labelledby="company-profile-heading">
        <h2 id="company-profile-heading">Perfil de empresa</h2>
        {isLoadingCompany && <p className="muted">Cargando perfil de empresa...</p>}
        {!isLoadingCompany && companyError && (
          <div role="alert" className="form-error"><p>{companyError}</p></div>
        )}
        {companySuccess && <p role="status" className="form-success">{companySuccess}</p>}
        {!isLoadingCompany && company && (
          <div>
            <p><strong>{company.name}</strong></p>
            {company.description && <p className="muted">{company.description}</p>}
            {company.location && <p className="muted">Ubicación: {company.location}</p>}
            {company.website && <p className="muted">Web: {company.website}</p>}
          </div>
        )}
        {!isLoadingCompany && !company && (
          <form onSubmit={handleCreateCompany} className="auth-form" noValidate>
            <p className="muted">Antes de publicar vacantes, crea el perfil de tu empresa.</p>
            <label className="field">
              <span>Nombre de la empresa</span>
              <input value={companyName} onChange={(e) => setCompanyName(e.target.value)} required />
            </label>
            <label className="field">
              <span>Descripción (opcional)</span>
              <textarea value={companyDescription} onChange={(e) => setCompanyDescription(e.target.value)} rows={3} />
            </label>
            <label className="field">
              <span>Web (opcional)</span>
              <input value={companyWebsite} onChange={(e) => setCompanyWebsite(e.target.value)} placeholder="https://..." />
            </label>
            <label className="field">
              <span>Ubicación (opcional)</span>
              <input value={companyLocation} onChange={(e) => setCompanyLocation(e.target.value)} />
            </label>
            <button type="submit" className="btn btn--primary" disabled={isSavingCompany}>
              {isSavingCompany ? 'Guardando...' : 'Crear perfil de empresa'}
            </button>
          </form>
        )}
      </section>

      <h2>Publicar nueva vacante</h2>
      {!company && !isLoadingCompany ? (
        <div className="info-card"><p className="muted">Crea primero el perfil de empresa para poder publicar vacantes.</p></div>
      ) : (
        <VacancyForm onSubmitVacancy={handleCreateVacancy} isSubmitting={isSubmitting} />
      )}

      {company ? (
        <CompanyVacancyMatching
          accessToken={accessToken}
          refreshKey={createdVacancies.length}
        />
      ) : (
        !isLoadingCompany && (
          <div className="info-card">
            <p className="muted">Crea primero el perfil de empresa para ver matching por vacante.</p>
          </div>
        )
      )}

      {createdVacancies.length > 0 && (
        <div className="info-card" aria-label="Vacantes publicadas en esta sesión">
          <h3>Vacantes creadas ({createdVacancies.length})</h3>
          <ul>
            {createdVacancies.map((vacancy) => (
              <li key={vacancy.id}>
                <strong>{vacancy.title}</strong> ({vacancy.seniority} ? {vacancy.work_mode} ? {vacancy.status})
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
        {!company && !isLoadingCompany && <p className="muted">Crea el perfil de empresa para ver solicitudes y matches.</p>}
        {company && isLoadingRequests && <p role="status">Cargando solicitudes...</p>}
        {company && matchesError && (
          <div role="alert" className="form-error">
            <p>{matchesError}</p>
            <button type="button" className="btn btn--secondary" onClick={() => { setIsLoadingRequests(true); setRequestsRefreshKey((k) => k + 1) }}>
              Reintentar
            </button>
          </div>
        )}
        {company && !isLoadingRequests && !matchesError && (
          <p>Intereses expresados: {interests.filter((interest) => interest.state === 'active').length}</p>
        )}
        {company && !isLoadingRequests && !matchesError && matches.length === 0 && (
          <p className="muted">Aún no hay matches mutuos.</p>
        )}
        {company && matches.length > 0 && (
          <ul className="interaction-list">
            {matches.map((match) => (
              <li key={match.id} className="interaction-list__item">
                <strong>Solicitud para vacante #{match.vacancy_id}</strong>
                {match.state === 'closed' ? (
                  <p>Match cerrado.</p>
                ) : match.contact_released && match.contact ? (
                  <p>
                    Contacto autorizado: {match.contact.name} ? {' '}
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
