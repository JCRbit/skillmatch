import { useEffect, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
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

  const [isSubmitting, setIsSubmitting] = useState(false)
  const [createdVacancies, setCreatedVacancies] = useState<VacancyRecord[]>([])
  const [vacancyNotice, setVacancyNotice] = useState<string | null>(null)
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
      setIsLoadingRequests(true)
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
      setActiveTab('vacantes')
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
      setCreatedVacancies((prev) => [created, ...prev])
      setVacancyNotice(t('company:dashboard.vacancyPublished', { title: created.title }))
      setRequestsRefreshKey((k) => k + 1)
    } finally {
      setIsSubmitting(false)
    }
  }

  function handleWithdrawInterest(candidateId: number) {
    setInterestedCandidateIds((prev) => prev.filter((id) => id !== candidateId))
  }

  function openTab(tab: CompanyTab) {
    setActiveTab(tab)
    if (tab === 'solicitudes' && company && accessToken) {
      setRequestsRefreshKey((k) => k + 1)
    }
  }

  const activeInterests = interests.filter((interest) => interest.state === 'active').length
  const pendingMatches = matches.filter((match) => match.state === 'active' && !match.contact_released).length

  const tabs: { id: CompanyTab; label: string; count?: number }[] = [
    { id: 'perfil', label: t('company:dashboard.tabs.profile') },
    { id: 'vacantes', label: t('company:dashboard.tabs.vacancies'), count: createdVacancies.length },
    { id: 'encaje', label: t('company:dashboard.tabs.matching') },
    { id: 'solicitudes', label: t('company:dashboard.tabs.requests'), count: activeInterests + pendingMatches },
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
          {!isLoadingCompany && company && (
            <div>
              <p><strong>{company.name}</strong></p>
              {company.description && <p className="muted">{company.description}</p>}
              {company.location && <p className="muted">{t('companyProfile.locationLabel')}: {company.location}</p>}
              {company.website && <p className="muted">{t('companyProfile.websiteLabel')}: {company.website}</p>}
              <p className="muted" style={{ marginTop: '0.75rem' }}>
                {t('companyProfile.ready')}
              </p>
            </div>
          )}
          {!isLoadingCompany && !company && (
            <form onSubmit={handleCreateCompany} className="auth-form" noValidate>
              <p className="muted">{t('companyProfile.createHint')}</p>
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
              <button type="submit" className="btn btn--primary" disabled={isSavingCompany}>
                {isSavingCompany ? t('companyProfile.saving') : t('companyProfile.createButton')}
              </button>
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

          {createdVacancies.length > 0 && (
            <div className="info-card" aria-label="Vacantes publicadas en esta sesión" style={{ marginTop: '1rem' }}>
              <h3>Vacantes creadas ({createdVacancies.length})</h3>
              <ul>
                {createdVacancies.map((vacancy) => (
                  <li key={vacancy.id} style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem', padding: '0.5rem 0', borderBottom: '1px solid #eee' }}>
                    <span>
                      <strong>{vacancy.title}</strong>{' '}
                      <span className="muted">({vacancy.seniority} · {vacancy.work_mode} · {vacancy.status})</span>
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
                refreshKey={createdVacancies.length}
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
            <p className="muted">
              {t('company:dashboard.interestsExpressed')} <strong>{activeInterests}</strong> · {t('company:dashboard.matchesLabel')} <strong>{matches.length}</strong>
            </p>
          )}
          {company && !isLoadingRequests && !matchesError && matches.length === 0 && (
            <p className="muted">{t('company:dashboard.noMutualMatches')}</p>
          )}
          {company && matches.length > 0 && (
            <ul className="interaction-list">
              {matches.map((match) => (
                <li key={match.id} className="interaction-list__item">
                  <strong>{t('company:dashboard.requestForVacancy', { id: match.vacancy_id })}</strong>
                  {match.state === 'closed' ? (
                    <p>{t('company:dashboard.matchClosed')}</p>
                  ) : match.contact_released && match.contact ? (
                    <p className="form-success" style={{ padding: '0.5rem' }}>
                      Contacto autorizado: {match.contact.name} ·{' '}
                      <a href={`mailto:${match.contact.email}`}>{match.contact.email}</a>
                    </p>
                  ) : (
                    <p style={{ color: '#92400e' }}>{t('company:dashboard.mutualPending')}</p>
                  )}
                </li>
              ))}
            </ul>
          )}

          <CompanyMatchStatusPanel
            interestedCandidateIds={interestedCandidateIds}
            onWithdraw={handleWithdrawInterest}
          />
        </section>
      )}
    </section>
  )
}
