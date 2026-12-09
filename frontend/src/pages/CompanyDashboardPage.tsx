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
import { useAuth } from '../context/useAuth'
import type { VacancyCreatePayload, VacancyRecord } from '../types/vacancy'

type CompanyTab = 'perfil' | 'vacantes' | 'encaje' | 'solicitudes'

export function CompanyDashboardPage() {
  const { session } = useAuth()
  const { t } = useTranslation(['company', 'common'])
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
    if (!company || !accessToken) return
    let active = true
    async function loadVacancies() {
      await Promise.resolve()
      if (!active) return
      setIsLoadingVacancies(true)
      try {
        const items = await listCompanyVacancies(accessToken)
        if (active) {
          setCompanyVacancies(items)
          setVacanciesError(null)
        }
      } catch (err: unknown) {
        if (active) {
          setVacanciesError(err instanceof Error ? err.message : 'No se pudieron cargar tus vacantes.')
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
    if (!company || !accessToken) {
      return
    }
    let active = true
    async function loadRequests() {
      setIsLoadingRequests(true)
      try {
        const [companyMatches, incomingInterests] = await Promise.all([
          listCompanyMatches(accessToken),
          listCompanyCandidateInterests(accessToken),
        ])
        if (active) {
          setMatches(companyMatches)
          setCandidateInterests(incomingInterests)
          setMatchesError(null)
        }
      } catch {
        if (active) setMatchesError('No se pudieron cargar las solicitudes. Int?ntalo de nuevo.')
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
      const payload = {
        name: companyName.trim(),
        description: companyDescription.trim(),
        website: companyWebsite.trim(),
        location: companyLocation.trim(),
      }
      const saved = company
        ? await updateMyCompany(payload, accessToken)
        : await createMyCompany(payload, accessToken)
      setCompany(saved)
      setCompanySuccess(company ? 'Perfil de empresa actualizado.' : 'Perfil de empresa creado correctamente.')
      setIsEditingCompany(false)
      if (!company) setActiveTab('vacantes')
    } catch (err) {
      setCompanyError(err instanceof Error ? err.message : 'No se pudo crear el perfil de empresa.')
    } finally {
      setIsSavingCompany(false)
    }
  }

  async function handleCreateVacancy(payload: VacancyCreatePayload) {
    if (!company) {
      throw new Error(t('company:dashboard.createCompanyFirst'))
    }
    setIsSubmitting(true)
    setVacancyNotice(null)
    try {
      const created = await createCompanyVacancy(payload, session?.accessToken)
      setCompanyVacancies((prev) => [created, ...prev.filter((item) => item.id !== created.id)])
      setVacancyNotice(t('company:dashboard.vacancyPublished', { title: created.title }))
      setVacanciesRefreshKey((key) => key + 1)
      setRequestsRefreshKey((k) => k + 1)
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
      await createCompanyInterest(accessToken, item.vacancy_id, item.candidate_id)
      setRequestsRefreshKey((current) => current + 1)
    } catch (err) {
      setMatchesError(err instanceof Error ? err.message : 'No se pudo registrar el inter?s.')
    } finally {
      setPendingInterestKey(null)
    }
  }

  function openTab(tab: CompanyTab) {
    setActiveTab(tab)
    if (tab === 'solicitudes' && company && accessToken) {
      setRequestsRefreshKey((k) => k + 1)
    }
  }

  const tabs: { id: CompanyTab; label: string; count?: number }[] = [
    { id: 'perfil', label: t('company:dashboard.tabs.profile') },
    { id: 'vacantes', label: t('company:dashboard.tabs.vacancies'), count: companyVacancies.length },
    { id: 'encaje', label: t('company:dashboard.tabs.matching') },
    { id: 'solicitudes', label: t('company:dashboard.tabs.requests'), count: candidateInterests.length },
  ]

  return (
    <section className="dashboard-card">
      <p className="eyebrow">{t('company:dashboard.eyebrow')}</p>
      <h1>{t('company:dashboard.title')}</h1>
      <p className="lead">
        {t('company:dashboard.lead', { email: session?.email ?? '' })}
      </p>

      <div className="match-tabs" role="tablist" aria-label={t('company:dashboard.sectionsLabel')}>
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
            {typeof tab.count === 'number' && tab.count > 0 ? ` (${tab.count})` : ''}
          </button>
        ))}
      </div>

      {activeTab === 'perfil' && (
        <section className="info-card" aria-labelledby="company-profile-heading">
          <h2 id="company-profile-heading">{t('company:dashboard.profileTitle')}</h2>
          {isLoadingCompany && <p className="muted">{t('company:dashboard.loadingProfile')}</p>}
          {!isLoadingCompany && companyError && (
            <div role="alert" className="form-error"><p>{companyError}</p></div>
          )}
          {companySuccess && <p role="status" className="form-success">{companySuccess}</p>}
          {!isLoadingCompany && company && !isEditingCompany && (
            <div>
              <p><strong>{company.name}</strong></p>
              {company.description && <p className="muted">{company.description}</p>}
              {company.location && <p className="muted">{t('companyProfile.locationLabel')}: {company.location}</p>}
              {company.website && <p className="muted">{t('companyProfile.websiteLabel')}: {company.website}</p>}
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
                    setCompanyError(null)
                    setCompanySuccess(null)
                  }}
                >
                  Editar perfil
                </button>
              </div>
            </div>
          )}
          {!isLoadingCompany && (!company || isEditingCompany) && (
            <form onSubmit={handleCreateCompany} className="auth-form" noValidate>
              {!company && <p className="muted">{t('companyProfile.createHint')}</p>}
              <label className="field">
                <span>{t('companyProfile.nameLabel')}</span>
                <input value={companyName} onChange={(e) => setCompanyName(e.target.value)} required />
              </label>
              <label className="field">
                <span>{t('companyProfile.descriptionLabel')}</span>
                <textarea value={companyDescription} onChange={(e) => setCompanyDescription(e.target.value)} rows={3} />
              </label>
              <label className="field">
                <span>{t('companyProfile.websiteOptionalLabel')}</span>
                <input value={companyWebsite} onChange={(e) => setCompanyWebsite(e.target.value)} placeholder="https://..." />
              </label>
              <label className="field">
                <span>{t('companyProfile.locationOptionalLabel')}</span>
                <input value={companyLocation} onChange={(e) => setCompanyLocation(e.target.value)} />
              </label>
              <div className="hero-actions">
                <button type="submit" className="btn btn--primary" disabled={isSavingCompany}>
                  {isSavingCompany ? t('companyProfile.saving') : company ? 'Guardar cambios' : t('companyProfile.createButton')}
                </button>
                {company && isEditingCompany && (
                  <button type="button" className="btn btn--secondary" onClick={() => setIsEditingCompany(false)}>
                    Cancelar
                  </button>
                )}
              </div>
            </form>
          )}
        </section>
      )}

      {activeTab === 'vacantes' && (
        <section aria-labelledby="vacancies-heading">
          <h2 id="vacancies-heading">{t('vacanciesSection.publishTitle')}</h2>
          {vacancyNotice && <p role="status" className="form-success">{vacancyNotice}</p>}
          {!company && !isLoadingCompany ? (
            <div className="info-card"><p className="muted">{t('vacanciesSection.createProfileFirst')}</p></div>
          ) : (
            <VacancyForm onSubmitVacancy={handleCreateVacancy} isSubmitting={isSubmitting} />
          )}

          {isLoadingVacancies && <p role="status" className="muted">Cargando vacantes...</p>}
          {vacanciesError && (
            <div role="alert" className="form-error">
              <p>{vacanciesError}</p>
              <button type="button" className="btn btn--secondary" onClick={() => setVacanciesRefreshKey((k) => k + 1)}>Reintentar</button>
            </div>
          )}
          {!isLoadingVacancies && !vacanciesError && companyVacancies.length === 0 && company && (
            <div className="info-card" style={{ marginTop: '1rem' }}>
              <p className="muted">A?n no hay vacantes. Crea la primera para empezar a ver encaje.</p>
            </div>
          )}
          {!isLoadingVacancies && companyVacancies.length > 0 && (
            <div className="info-card" aria-label="Vacantes publicadas" style={{ marginTop: '1rem' }}>
              <h3>Vacantes ({companyVacancies.length})</h3>
              <ul>
                {companyVacancies.map((vacancy) => (
                  <li key={vacancy.id} style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', padding: '0.5rem 0', borderBottom: '1px solid #eee' }}>
                    <span>
                      <strong>{vacancy.title}</strong>{' '}
                      <span className="muted">({vacancy.seniority} - {vacancy.work_mode} - {vacancy.status})</span>
                    </span>
                    <button type="button" className="btn btn--ghost" onClick={() => setActiveTab('encaje')}>
                      Ver encaje
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
      )}

      {activeTab === 'encaje' && (
        <section aria-labelledby="fit-heading">
          <h2 id="fit-heading">{t('company:dashboard.fitTitle')}</h2>
          {!company && !isLoadingCompany ? (
            <div className="info-card">
              <p className="muted">{t('company:dashboard.createProfileForMatching')}</p>
            </div>
          ) : (
            <>
              <CompanyVacancyMatching
                accessToken={accessToken}
                refreshKey={companyVacancies.length}
              />

            </>
          )}
        </section>
      )}

      {activeTab === 'solicitudes' && (
        <section aria-labelledby="company-requests-heading">
          <h2 id="company-requests-heading">{t('company:dashboard.requestsTitle')}</h2>
          <p>{t('company:dashboard.requestsPrivacy')}</p>
          {!company && !isLoadingCompany && <p className="muted">{t('company:dashboard.createProfileForRequests')}</p>}
          {company && isLoadingRequests && <p role="status">{t('company:dashboard.loadingRequests')}</p>}
          {company && matchesError && (
            <div role="alert" className="form-error">
              <p>{matchesError}</p>
              <button type="button" className="btn btn--secondary" onClick={() => { setIsLoadingRequests(true); setRequestsRefreshKey((k) => k + 1) }}>
                Reintentar
              </button>
            </div>
          )}
          {company && !isLoadingRequests && !matchesError && (
            <CompanyMatchStatusPanel
              items={candidateInterests}
              matches={matches}
              vacancyTitles={new Map(companyVacancies.map((vacancy) => [vacancy.id, vacancy.title]))}
              pendingInterestKey={pendingInterestKey}
              onExpressInterest={(item) => { void handleExpressInterest(item) }}
            />
          )}
        </section>
      )}
    </section>
  )
}
