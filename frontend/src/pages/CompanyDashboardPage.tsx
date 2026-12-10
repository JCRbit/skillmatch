
import { useEffect, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import {
  createMyCompany,
  getMyCompany,
  updateMyCompany,
  type CompanyRecord,
} from '../api/companies'
import {
  createCompanyInterest,
  listCompanyCandidateInterests,
  listCompanyMatches,
  type CompanyCandidateInterestRecord,
  type MatchRecord,
} from '../api/interactions'
import { createCompanyVacancy, listCompanyVacancies } from '../api/vacancies'
import { CompanyMatchStatusPanel } from '../components/CompanyMatchStatusPanel'
import { CompanyVacancyMatching } from '../components/CompanyVacancyMatching'
import { VacancyForm } from '../components/VacancyForm'
import { AccountAccessMethodsCard } from '../components/AccountAccessMethodsCard'
import { useAuth } from '../context/useAuth'
import type { VacancyCreatePayload, VacancyRecord } from '../types/vacancy'

type CompanyTab = 'perfil' | 'vacantes' | 'encaje' | 'solicitudes' | 'acceso'

export function CompanyDashboardPage() {
  const { session } = useAuth()
  const accessToken = session?.accessToken

  const [activeTab, setActiveTab] = useState<CompanyTab>('perfil')
  const [company, setCompany] = useState<CompanyRecord | null>(null)
  const [isLoadingCompany, setIsLoadingCompany] = useState(true)
  const [companyError, setCompanyError] = useState<string | null>(null)
  const [companySuccess, setCompanySuccess] = useState<string | null>(null)
  const [isSavingCompany, setIsSavingCompany] = useState(false)
  const [companyName, setCompanyName] = useState('')
  const [companyDescription, setCompanyDescription] = useState('')
  const [companyWebsite, setCompanyWebsite] = useState('')
  const [companyLocation, setCompanyLocation] = useState('')
  const [isEditingCompany, setIsEditingCompany] = useState(false)

  const [isSubmitting, setIsSubmitting] = useState(false)
  const [companyVacancies, setCompanyVacancies] = useState<VacancyRecord[]>([])
  const [isLoadingVacancies, setIsLoadingVacancies] = useState(false)
  const [vacanciesError, setVacanciesError] = useState<string | null>(null)
  const [vacanciesRefreshKey, setVacanciesRefreshKey] = useState(0)
  const [vacancyNotice, setVacancyNotice] = useState<string | null>(null)

  const [matches, setMatches] = useState<MatchRecord[]>([])
  const [candidateInterests, setCandidateInterests] = useState<CompanyCandidateInterestRecord[]>([])
  const [isLoadingRequests, setIsLoadingRequests] = useState(false)
  const [matchesError, setMatchesError] = useState<string | null>(null)
  const [pendingInterestKey, setPendingInterestKey] = useState<string | null>(null)
  const [requestsRefreshKey, setRequestsRefreshKey] = useState(0)

  const isCompanyLoading = Boolean(accessToken) && isLoadingCompany

  useEffect(() => {
    if (!accessToken) return

    let active = true
    const token = accessToken

    async function loadCompany() {
      try {
        const result = await getMyCompany(token)
        if (active) {
          setCompany(result)
          setCompanyError(null)
        }
      } catch (err) {
        if (active) {
          setCompanyError(
            err instanceof Error
              ? err.message
              : 'No se pudo cargar el perfil de empresa.',
          )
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
    if (!company || !accessToken) return

    let active = true
    const token = accessToken

    async function loadVacancies() {
      setIsLoadingVacancies(true)

      try {
        const items = await listCompanyVacancies(token)
        if (active) {
          setCompanyVacancies(items)
          setVacanciesError(null)
        }
      } catch (err: unknown) {
        if (active) {
          setVacanciesError(
            err instanceof Error
              ? err.message
              : 'No se pudieron cargar tus vacantes.',
          )
        }
      } finally {
        if (active) setIsLoadingVacancies(false)
      }
    }

    void loadVacancies()

    return () => {
      active = false
    }
  }, [company, accessToken, vacanciesRefreshKey])

  useEffect(() => {
    if (!company || !accessToken) return

    let active = true
    const token = accessToken

    async function loadRequests() {
      setIsLoadingRequests(true)
      setMatchesError(null)

      try {
        const [interestItems, matchItems] = await Promise.all([
          listCompanyCandidateInterests(token),
          listCompanyMatches(token),
        ])

        if (active) {
          setCandidateInterests(interestItems)
          setMatches(matchItems)
        }
      } catch (err: unknown) {
        if (active) {
          setMatchesError(
            err instanceof Error
              ? err.message
              : 'No se pudieron cargar las solicitudes y los matches.',
          )
        }
      } finally {
        if (active) setIsLoadingRequests(false)
      }
    }

    void loadRequests()

    return () => {
      active = false
    }
  }, [company, accessToken, requestsRefreshKey])

  async function handleSaveCompany(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setCompanyError(null)
    setCompanySuccess(null)

    if (!companyName.trim()) {
      setCompanyError('El nombre de la empresa es obligatorio.')
      return
    }

    if (!accessToken) return

    setIsSavingCompany(true)

    try {
      const payload = {
        name: companyName.trim(),
        description: companyDescription.trim() || null,
        website: companyWebsite.trim() || null,
        location: companyLocation.trim() || null,
      }

      const saved = company
        ? await updateMyCompany(payload, accessToken)
        : await createMyCompany(payload, accessToken)

      setCompany(saved)
      setCompanySuccess(
        company
          ? 'Perfil de empresa actualizado.'
          : 'Perfil de empresa creado correctamente.',
      )
      setIsEditingCompany(false)

      if (!company) setActiveTab('vacantes')
    } catch (err) {
      setCompanyError(
        err instanceof Error
          ? err.message
          : 'No se pudo guardar el perfil de empresa.',
      )
    } finally {
      setIsSavingCompany(false)
    }
  }

  async function handleCreateVacancy(payload: VacancyCreatePayload) {
    if (!company) {
      throw new Error('Crea primero el perfil de empresa antes de publicar una vacante.')
    }

    if (!accessToken) {
      throw new Error('No hay una sesión activa.')
    }

    setIsSubmitting(true)
    setVacancyNotice(null)

    try {
      const created = await createCompanyVacancy(payload, accessToken)

      setCompanyVacancies((prev) => [
        created,
        ...prev.filter((item) => item.id !== created.id),
      ])

      setVacancyNotice(
        `Vacante guardada: ${created.title}. Ya puedes revisarla en Encaje.`,
      )
      setVacanciesRefreshKey((key) => key + 1)
      setRequestsRefreshKey((key) => key + 1)
    } finally {
      setIsSubmitting(false)
    }
  }

  async function handleExpressInterest(item: CompanyCandidateInterestRecord) {
    if (!accessToken) return

    const key = `${item.vacancy_id}:${item.candidate_id}`
    setPendingInterestKey(key)
    setMatchesError(null)

    try {
      await createCompanyInterest(
        accessToken,
        item.vacancy_id,
        item.candidate_id,
      )
      setRequestsRefreshKey((current) => current + 1)
    } catch (err) {
      setMatchesError(
        err instanceof Error
          ? err.message
          : 'No se pudo registrar el interés.',
      )
    } finally {
      setPendingInterestKey(null)
    }
  }

  function openTab(tab: CompanyTab) {
    setActiveTab(tab)

    if (tab === 'solicitudes' && company && accessToken) {
      setRequestsRefreshKey((key) => key + 1)
    }
  }

  const { t } = useTranslation('company')
  const tabs: { id: CompanyTab; label: string; count?: number }[] = [
    { id: 'perfil', label: t('dashboard.tabs.profile') },
    { id: 'vacantes', label: t('dashboard.tabs.vacancies'), count: companyVacancies.length },
    { id: 'encaje', label: t('dashboard.tabs.matching') },
    { id: 'solicitudes', label: t('dashboard.tabs.requests'), count: candidateInterests.length },
    { id: 'acceso', label: t('dashboard.tabs.access') },
  ]

  return (
    <section className="dashboard-card">
      <p className="eyebrow">Espacio protegido · Rol Empresa</p>
      <h1>{t('dashboard.title')}</h1>
      <p className="lead">
        Sesión activa como <strong>{session?.email}</strong>. Gestiona perfil,
        vacantes y solicitudes desde pestañas conectadas.
      </p>

      <div className="match-tabs" role="tablist" aria-label={t('dashboard.sectionsLabel')}>
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.id}
            className={`match-tab ${activeTab === tab.id ? 'match-tab--active' : ''}`}
            onClick={() => openTab(tab.id)}
          >
            {tab.label}
            {typeof tab.count === 'number' && tab.count > 0
              ? ` (${tab.count})`
              : ''}
          </button>
        ))}
      </div>

      {activeTab === 'perfil' && (
        <section className="info-card" aria-labelledby="company-profile-heading">
          <h2 id="company-profile-heading">Perfil de empresa</h2>

          {isCompanyLoading && (
            <p className="muted">Cargando perfil de empresa...</p>
          )}

          {!isCompanyLoading && companyError && (
            <div role="alert" className="form-error">
              <p>{companyError}</p>
            </div>
          )}

          {companySuccess && (
            <p role="status" className="form-success">{companySuccess}</p>
          )}

          {!isCompanyLoading && company && !isEditingCompany && (
            <div className="company-profile-view">
              <p className="company-profile-view__name"><strong>{company.name}</strong></p>
              {company.description && (
                <p className="muted">{company.description}</p>
              )}
              {company.location && (
                <p className="muted">Ubicación: {company.location}</p>
              )}
              {company.website && (
                <p className="muted">Web: {company.website}</p>
              )}

              <div className="hero-actions">
                <button
                  type="button"
                  className="btn btn--secondary"
                  onClick={() => {
                    setCompanyName(company.name)
                    setCompanyDescription(company.description ?? '')
                    setCompanyWebsite(company.website ?? '')
                    setCompanyLocation(company.location ?? '')
                    setIsEditingCompany(true)
                  }}
                >
                  Editar perfil
                </button>
              </div>
            </div>
          )}

          {!isCompanyLoading && (!company || isEditingCompany) && (
            <form onSubmit={handleSaveCompany} className="auth-form" noValidate>
              {!company && (
                <p className="muted">
                  Antes de publicar vacantes, crea el perfil de tu empresa.
                </p>
              )}

              <label className="field">
                <span>Nombre de la empresa</span>
                <input
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  required
                />
              </label>

              <label className="field">
                <span>Descripción (opcional)</span>
                <textarea
                  value={companyDescription}
                  onChange={(e) => setCompanyDescription(e.target.value)}
                  rows={3}
                />
              </label>

              <label className="field">
                <span>Web (opcional)</span>
                <input
                  value={companyWebsite}
                  onChange={(e) => setCompanyWebsite(e.target.value)}
                  placeholder="https://..."
                />
              </label>

              <label className="field">
                <span>Ubicación (opcional)</span>
                <input
                  value={companyLocation}
                  onChange={(e) => setCompanyLocation(e.target.value)}
                />
              </label>

              <div className="form-actions">
                {company && (
                  <button
                    type="button"
                    className="btn btn--ghost"
                    onClick={() => setIsEditingCompany(false)}
                  >
                    Cancelar
                  </button>
                )}

                <button
                  type="submit"
                  className="btn btn--primary"
                  disabled={isSavingCompany}
                >
                  {isSavingCompany
                    ? 'Guardando...'
                    : company
                      ? 'Guardar cambios'
                      : 'Crear perfil de empresa'}
                </button>
              </div>
            </form>
          )}
        </section>
      )}

      {activeTab === 'acceso' && (
        <div role="tabpanel" style={{ marginTop: 16 }}>
          <AccountAccessMethodsCard />
        </div>
      )}

      {activeTab === 'vacantes' && (
        <section aria-labelledby="vacancies-heading">
          <h2 id="vacancies-heading">Publicar nueva vacante</h2>

          {vacancyNotice && (
            <p role="status" className="form-success">{vacancyNotice}</p>
          )}

          {!company && !isCompanyLoading ? (
            <div className="info-card">
              <p className="muted">
                Crea primero el perfil de empresa para poder publicar vacantes.
              </p>
            </div>
          ) : (
            <VacancyForm
              onSubmitVacancy={handleCreateVacancy}
              isSubmitting={isSubmitting}
            />
          )}

          {isLoadingVacancies && (
            <p role="status" className="muted">
              Cargando tus vacantes guardadas…
            </p>
          )}

          {vacanciesError && (
            <div role="alert" className="form-error">
              <p>{vacanciesError}</p>
              <button
                type="button"
                className="btn btn--secondary"
                onClick={() => setVacanciesRefreshKey((key) => key + 1)}
              >
                Reintentar
              </button>
            </div>
          )}

          {!isLoadingVacancies && !vacanciesError && companyVacancies.length > 0 && (
            <div
              className="info-card company-vacancies-card"
              aria-label="Vacantes de la empresa"
            >
              <h3>Tus vacantes ({companyVacancies.length})</h3>
              <ul>
                {companyVacancies.map((vacancy) => (
                  <li key={vacancy.id} className="company-vacancy-row">
                    <span>
                      <strong>{vacancy.title}</strong>{' '}
                      <span className="muted">
                        ({vacancy.seniority} · {vacancy.work_mode} · {vacancy.status})
                      </span>
                    </span>
                    <button
                      type="button"
                      className="btn btn--ghost"
                      onClick={() => openTab('encaje')}
                    >
                      Ver encaje
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {!isLoadingVacancies && !vacanciesError && company && companyVacancies.length === 0 && (
            <div className="info-card company-vacancies-card">
              <p className="muted">Todavía no tienes vacantes guardadas.</p>
            </div>
          )}
        </section>
      )}

      {activeTab === 'encaje' && (
        <section aria-labelledby="fit-heading">
          <h2 id="fit-heading">Encaje y descubrimiento</h2>

          {!company && !isCompanyLoading ? (
            <div className="info-card">
              <p className="muted">
                Crea primero el perfil de empresa para ver matching por vacante.
              </p>
            </div>
          ) : (
            <CompanyVacancyMatching
              accessToken={accessToken}
              refreshKey={vacanciesRefreshKey}
            />
          )}
        </section>
      )}

      {activeTab === 'solicitudes' && (
        <section aria-labelledby="company-requests-heading">
          <h2 id="company-requests-heading">Solicitudes y matches</h2>
          <p>
            Los datos personales solo aparecen después de que el candidato
            autorice compartir su contacto.
          </p>

          {!company && !isCompanyLoading && (
            <p className="muted">
              Crea el perfil de empresa para ver solicitudes y matches.
            </p>
          )}

          {company && isLoadingRequests && (
            <p role="status">Cargando solicitudes...</p>
          )}

          {company && matchesError && (
            <div role="alert" className="form-error">
              <p>{matchesError}</p>
              <button
                type="button"
                className="btn btn--secondary"
                onClick={() => {
                  setIsLoadingRequests(true)
                  setRequestsRefreshKey((key) => key + 1)
                }}
              >
                Reintentar
              </button>
            </div>
          )}

          {company && !isLoadingRequests && !matchesError && (
            <p className="muted">
              Candidatos interesados: <strong>{candidateInterests.length}</strong>
              {' · '}
              Matches: <strong>{matches.length}</strong>
            </p>
          )}

          {company && !isLoadingRequests && !matchesError && (
            <CompanyMatchStatusPanel
              items={candidateInterests}
              matches={matches}
              vacancyTitles={
                new Map(companyVacancies.map((vacancy) => [
                  vacancy.id,
                  vacancy.title,
                ]))
              }
              pendingInterestKey={pendingInterestKey}
              onExpressInterest={(item) => void handleExpressInterest(item)}
            />
          )}
        </section>
      )}
    </section>
  )
}
