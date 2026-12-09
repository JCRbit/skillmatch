import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import {
  CandidateApiError,
  createCandidateProfile,
  createCandidateSkill,
  deleteCandidateSkill,
  getCandidateCrossFunctionalDeclaration,
  getCandidateProfile,
  listCandidateSkills,
  saveCandidateCrossFunctionalDeclaration,
  setCandidateConsent,
  updateCandidateProfile,
  updateCandidateSkill,
  updateCandidateVisibility,
  type CandidateCrossFunctionalDeclaration,
  type CandidateCrossFunctionalDeclarationUpdate,
  type CandidateProfile,
  type CandidateSkill,
} from '../api/candidates'
import { listCandidateMatches, releaseMatchContact, type MatchRecord } from '../api/interactions'
import { ProfileAssistanceSection } from '../components/ProfileAssistanceSection'
import { CrossFunctionalDeclarationSection } from '../components/CrossFunctionalDeclarationSection'
import { ProfileForm } from '../components/ProfileForm'
import { SkillsSection } from '../components/SkillsSection'
import { VisibilitySection } from '../components/VisibilitySection'
import { useAuth } from '../context/useAuth'
import { CandidateOpportunitiesBoard } from '../components/CandidateOpportunitiesBoard'
import { RoleCardsComparison } from '../components/RoleCardsComparison'

export function TalentDashboardPage() {
  const { session } = useAuth()
  const { t } = useTranslation(['candidate', 'common'])
  const accessToken = session?.accessToken

  const [profile, setProfile] = useState<CandidateProfile | null>(null)
  const [skills, setSkills] = useState<CandidateSkill[]>([])

  const [declaration, setDeclaration] =
  useState<CandidateCrossFunctionalDeclaration | null>(null)
  const [situationResponse, setSituationResponse] = useState('')
  const [collaborationResponse, setCollaborationResponse] = useState('')
  const [isLoadingDeclaration, setIsLoadingDeclaration] = useState(false)
  const [isSavingDeclaration, setIsSavingDeclaration] = useState(false)
  const [declarationError, setDeclarationError] = useState<string | null>(null)
  const [declarationSuccess, setDeclarationSuccess] = useState<string | null>(null)

  const [displayName, setDisplayName] = useState('')
  const [summary, setSummary] = useState('')
  const [city, setCity] = useState('')
  const [languages, setLanguages] = useState('')
  const [discoverable, setDiscoverable] = useState(false)
  const [showLocation, setShowLocation] = useState(false)
  const [isSavingVisibility, setIsSavingVisibility] = useState(false)
  const [visibilityError, setVisibilityError] = useState<string | null>(null)
  const [visibilitySuccess, setVisibilitySuccess] = useState<string | null>(null)

  const [skillName, setSkillName] = useState('')
  const [skillLevel, setSkillLevel] =
    useState<CandidateSkill['level']>('beginner')
  const [editingSkillId, setEditingSkillId] = useState<number | null>(null)

  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [isLoadingSkills, setIsLoadingSkills] = useState(false)
  const [isSavingSkill, setIsSavingSkill] = useState(false)
  const [deletingSkillId, setDeletingSkillId] = useState<number | null>(null)

  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [profileLoadError, setProfileLoadError] = useState(false)
  const [skillError, setSkillError] = useState<string | null>(null)
  const [skillSuccess, setSkillSuccess] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    async function loadProfile() {
      if (!accessToken) {
        setError(t('candidate:dashboard.noSession'))
        setIsLoading(false)
        return
      }

      setIsLoading(true)
      setError(null)

      try {
        const result = await getCandidateProfile(accessToken)

        if (cancelled) return

        setProfile(result)
        setProfileLoadError(false)
        setDisplayName(result.display_name)
        setSummary(result.summary ?? '')
        setCity(result.city ?? '')
        setLanguages(result.languages.join(', '))
        setDiscoverable(result.visibility.discoverable)
        setShowLocation(result.visibility.show_location)

        setIsLoadingSkills(true)

        try {
          const loadedSkills = await listCandidateSkills(accessToken)

          if (!cancelled) {
            setSkills(loadedSkills)
          }
        } catch (err) {
          if (!cancelled) {
            setSkillError(
              err instanceof Error
                ? err.message
                : t('candidate:dashboard.loadSkillsError'),
            )
          }
        } finally {
          if (!cancelled) setIsLoadingSkills(false)
        }
      } catch (err) {
        if (cancelled) return

        if (err instanceof CandidateApiError && err.status === 404) {
          setProfileLoadError(false)
          setProfile(null)
          setSkills([])
          setDisplayName('')
          setSummary('')
          setCity('')
          setLanguages('')
          setDiscoverable(false)
          setShowLocation(false)
          setSkillError(null)
          setSkillSuccess(null)
        } else {
          setProfileLoadError(true)
          setError(
            err instanceof Error
              ? err.message
              : t('candidate:dashboard.loadProfileError'),
          )
        }
      } finally {
        if (!cancelled) setIsLoading(false)
      }
    }

    void loadProfile()

    return () => {
      cancelled = true
    }
  }, [accessToken, t])

  useEffect(() => {
    let cancelled = false

    async function loadDeclaration() {
      if (!accessToken || !profile) {
        setDeclaration(null)
        setSituationResponse('')
        setCollaborationResponse('')
        return
      }

      setIsLoadingDeclaration(true)
      setDeclarationError(null)

      try {
        const result = await getCandidateCrossFunctionalDeclaration(accessToken)

        if (cancelled) return

        setDeclaration(result)
        setSituationResponse(result?.situation_response ?? '')
        setCollaborationResponse(result?.collaboration_response ?? '')
      } catch (err) {
        if (!cancelled) {
          setDeclarationError(
            err instanceof Error
              ? err.message
              : 'No se pudo cargar la declaración.',
          )
        }
      } finally {
        if (!cancelled) setIsLoadingDeclaration(false)
      }
    }

    void loadDeclaration()

    return () => {
      cancelled = true
    }
  }, [accessToken, profile])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!accessToken) {
      setError(t('candidate:dashboard.noSession'))
      return
    }

    setIsSaving(true)
    setError(null)
    setSuccess(null)

    const payload = {
      display_name: displayName.trim(),
      summary: summary.trim() || null,
      city: city.trim() || null,
      languages: languages
        .split(',')
        .map((language) => language.trim().toLowerCase())
        .filter(Boolean),
    }

    try {
      const result = profile
        ? await updateCandidateProfile(payload, accessToken)
        : await createCandidateProfile(payload, accessToken)

      setProfile(result)
      setDiscoverable(result.visibility.discoverable)
      setShowLocation(result.visibility.show_location)
      setDisplayName(result.display_name)
      setSummary(result.summary ?? '')
      setCity(result.city ?? '')
      setLanguages(result.languages.join(', '))

      if (!profile) {
        setSkills([])
      }

      setSuccess(t('candidate:dashboard.saveProfileSuccess'))
    } catch (err) {
      setError(
        err instanceof Error ? err.message : t('candidate:dashboard.saveProfileError'),
      )
    } finally {
      setIsSaving(false)
    }
  }

  async function handleDeclarationSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (!accessToken) return

    setIsSavingDeclaration(true)
    setDeclarationError(null)
    setDeclarationSuccess(null)

    const payload: CandidateCrossFunctionalDeclarationUpdate = {
      situation_response: situationResponse,
      collaboration_response: collaborationResponse,
    }

    try {
      const result = await saveCandidateCrossFunctionalDeclaration(
        payload,
        accessToken,
      )

      setDeclaration(result)
      setSituationResponse(result.situation_response)
      setCollaborationResponse(result.collaboration_response)
      setDeclarationSuccess('Declaración guardada correctamente.')
    } catch (err) {
      setDeclarationError(
        err instanceof Error
          ? err.message
          : 'No se pudo guardar la declaración.',
      )
    } finally {
      setIsSavingDeclaration(false)
    }
  }

  async function handleVisibilitySubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!accessToken) {
      setVisibilityError(t('candidate:dashboard.noSession'))
      return
    }

    setIsSavingVisibility(true)
    setVisibilityError(null)
    setVisibilitySuccess(null)

    try {
      const result = await updateCandidateVisibility(
        {
          discoverable,
          show_location: showLocation,
        },
        accessToken,
      )

        await setCandidateConsent(
          'discovery',
          { granted: discoverable },
          accessToken,
        )

      setProfile((current) =>
        current ? { ...current, visibility: result } : current,
      )
      setDiscoverable(result.discoverable)
      setShowLocation(result.show_location)
      setVisibilitySuccess(t('candidate:dashboard.saveVisibilitySuccess'))
    } catch (err) {
      setVisibilityError(
        err instanceof Error
          ? err.message
          : t('candidate:dashboard.saveVisibilityError'),
      )
    } finally {
      setIsSavingVisibility(false)
    }
  }

  async function handleSkillSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!accessToken) {
      setSkillError(t('candidate:dashboard.noSession'))
      return
    }

    const name = skillName.trim()

    if (!name) {
      setSkillError(t('candidate:dashboard.skillNameRequired'))
      return
    }

    setIsSavingSkill(true)
    setSkillError(null)
    setSkillSuccess(null)

    try {
      if (editingSkillId !== null) {
        const updatedSkill = await updateCandidateSkill(
          editingSkillId,
          { name, level: skillLevel },
          accessToken,
        )

        setSkills((current) =>
          current.map((skill) =>
            skill.id === editingSkillId ? updatedSkill : skill,
          ),
        )

        setSkillSuccess(t('candidate:dashboard.skillUpdated'))
      } else {
        const createdSkill = await createCandidateSkill(
          { name, level: skillLevel },
          accessToken,
        )

        setSkills((current) => [...current, createdSkill])
        setSkillSuccess(t('candidate:dashboard.skillAdded'))
      }

      setSkillName('')
      setSkillLevel('beginner')
      setEditingSkillId(null)
    } catch (err) {
      setSkillError(
        err instanceof Error ? err.message : t('candidate:dashboard.skillSaveError'),
      )
    } finally {
      setIsSavingSkill(false)
    }
  }

  function handleEditSkill(skill: CandidateSkill) {
    setEditingSkillId(skill.id)
    setSkillName(skill.name)
    setSkillLevel(skill.level)
    setSkillError(null)
    setSkillSuccess(null)
  }

  function handleCancelSkillEdit() {
    setEditingSkillId(null)
    setSkillName('')
    setSkillLevel('beginner')
    setSkillError(null)
    setSkillSuccess(null)
  }

  async function handleDeleteSkill(skillId: number) {
    if (!accessToken) {
      setSkillError(t('candidate:dashboard.noSession'))
      return
    }

    if (!window.confirm(t('candidate:dashboard.confirmDeleteSkill'))) {
      return
    }

    setDeletingSkillId(skillId)
    setSkillError(null)
    setSkillSuccess(null)

    try {
      await deleteCandidateSkill(skillId, accessToken)

      setSkills((current) =>
        current.filter((skill) => skill.id !== skillId),
      )

      if (editingSkillId === skillId) {
        handleCancelSkillEdit()
      }

      setSkillSuccess(t('candidate:dashboard.skillDeleted'))
    } catch (err) {
      setSkillError(
        err instanceof Error ? err.message : t('candidate:dashboard.skillDeleteError'),
      )
    } finally {
      setDeletingSkillId(null)
    }
  }

  const [matches, setMatches] = useState<MatchRecord[]>([])
  const [isFetchingMatches, setIsFetchingMatches] = useState(false)
  const [loadingError, setLoadingError] = useState<string | null>(null)
  const [savingMatchId, setSavingMatchId] = useState<number | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  useEffect(() => {
    const token = session?.accessToken
    if (!token) return

    let active = true

    Promise.resolve().then(() => {
      if (active) setIsFetchingMatches(true)
    })

    listCandidateMatches(token)
      .then((result) => {
        if (active) {
          setLoadingError(null)
          setMatches(result)
        }
      })
      .catch(() => {
        if (active) {
          setLoadingError(t('candidate:dashboard.loadMatchesError'))
        }
      })
      .finally(() => {
        if (active) setIsFetchingMatches(false)
      })

    return () => {
      active = false
    }
  }, [session?.accessToken, t])

  const isLoadingMatches = Boolean(session?.accessToken) && isFetchingMatches
  const [activeTab, setActiveTab] = useState<'oportunidades' | 'role-cards' | 'matches' | 'perfil'>('oportunidades')

  async function handleReleaseContact(matchId: number) {
    if (!session?.accessToken) return

    setSavingMatchId(matchId)
    setActionError(null)

    try {
      const updated = await releaseMatchContact(session.accessToken, matchId)
      setMatches((current) =>
        current.map((match) => (match.id === matchId ? updated : match)),
      )
    } catch {
      setActionError(
        t('candidate:dashboard.releaseContactError'),
      )
    } finally {
      setSavingMatchId(null)
    }
  }

  if (isLoading) {
    return (
      <section className="dashboard-card" aria-busy="true">
        <p role="status">{t('candidate:dashboard.loadingProfile')}</p>
      </section>
    )
  }

  const tabs = [
    { id: 'oportunidades', label: t('candidate:dashboard.tabs.opportunities') },
    { id: 'role-cards', label: t('candidate:dashboard.tabs.roleCards') },
    { id: 'matches', label: t('candidate:dashboard.tabs.matches') },
    { id: 'perfil', label: t('candidate:dashboard.tabs.profile') },
  ] as const

  return (
    <section className="dashboard-card">
      <p className="eyebrow">{t('candidate:dashboard.eyebrow')}</p>
      <h1>{t('candidate:dashboard.title')}</h1>
      <p className="lead">
        {t('candidate:dashboard.lead', { email: session?.email ?? '' })}
      </p>

      <nav className="tab-nav" aria-label={t('candidate:dashboard.sectionsLabel')}>
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.id}
            className={activeTab === tab.id ? 'tab-btn tab-btn--active' : 'tab-btn'}
            onClick={() => setActiveTab(tab.id)}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      {activeTab === 'perfil' && (
        <div role="tabpanel">
          <h2>{profile ? t('candidate:dashboard.myProfile') : profileLoadError ? t('candidate:dashboard.myProfile') : t('candidate:dashboard.createProfile')}</h2>
          {(() => {
            const checks = [Boolean(profile?.display_name), Boolean(profile?.summary), Boolean(profile?.city), (profile?.languages?.length ?? 0) > 0, skills.length > 0, profile?.visibility?.discoverable !== undefined]
            const done = checks.filter(Boolean).length
            const pct = Math.round((done / checks.length) * 100)
            return (
              <div className="info-card" aria-label={t('candidate:dashboard.profileProgressAria')}>
                <p><strong>{t('candidate:dashboard.profileCompleteness')}</strong> {pct}%</p>
                <div style={{ background: '#e2e8f0', borderRadius: 999, height: 8, overflow: 'hidden' }}>
                  <div style={{ width: `${pct}%`, background: 'var(--c-primary)', height: '100%' }} />
                </div>
                <p className="muted">{t('candidate:dashboard.profileCompletenessHint')}</p>
              </div>
            )
          })()}
          {profileLoadError ? (
            <div role="alert" className="form-error"><p>{error}</p></div>
          ) : (
          <ProfileForm
            profile={profile}
            displayName={displayName}
            summary={summary}
            city={city}
            languages={languages}
            error={error}
            success={success}
            isSaving={isSaving}
            onDisplayNameChange={setDisplayName}
            onSummaryChange={setSummary}
            onCityChange={setCity}
            onLanguagesChange={setLanguages}
            onSubmit={handleSubmit}
          />
          )}

          {profile && (
            <VisibilitySection
              discoverable={discoverable}
              showLocation={showLocation}
              isSaving={isSavingVisibility}
              error={visibilityError}
              success={visibilitySuccess}
              onDiscoverableChange={setDiscoverable}
              onShowLocationChange={setShowLocation}
              onSubmit={handleVisibilitySubmit}
            />
          )}

          {profile && (
            <SkillsSection
              skills={skills}
              isLoadingSkills={isLoadingSkills}
              skillName={skillName}
              skillLevel={skillLevel}
              editingSkillId={editingSkillId}
              isSavingSkill={isSavingSkill}
              deletingSkillId={deletingSkillId}
              skillError={skillError}
              skillSuccess={skillSuccess}
              onSkillNameChange={setSkillName}
              onSkillLevelChange={setSkillLevel}
              onEditSkill={handleEditSkill}
              onDeleteSkill={(skillId) => void handleDeleteSkill(skillId)}
              onSubmit={handleSkillSubmit}
              onCancelSkillEdit={handleCancelSkillEdit}
            />
          )}
          {profile && (
            <CrossFunctionalDeclarationSection
              declaration={declaration}
              situationResponse={situationResponse}
              collaborationResponse={collaborationResponse}
              isLoading={isLoadingDeclaration}
              isSaving={isSavingDeclaration}
              error={declarationError}
              success={declarationSuccess}
              onSituationResponseChange={setSituationResponse}
              onCollaborationResponseChange={setCollaborationResponse}
              onSubmit={handleDeclarationSubmit}
            />
          )}
          {profile && accessToken && (
            <ProfileAssistanceSection accessToken={accessToken} />
          )}
          <p>
            <Link to="/talento/proyectos" className="btn btn--primary">
              Mis proyectos y evidencias
            </Link>{' '}
            <Link to="/talento/entrevista" className="btn btn--secondary">
              Practicar entrevista
            </Link>
          </p>
        </div>
      )}

      {activeTab === 'matches' && (
        <div role="tabpanel">
          <section className="interaction-panel" aria-labelledby="candidate-matches-heading">
            <h2 id="candidate-matches-heading">{t('candidate:dashboard.matchesTitle')}</h2>
            <p>{t('candidate:dashboard.matchesPrivacy')}</p>
            {isLoadingMatches && <p role="status">{t('candidate:dashboard.loadingMatches')}</p>}
            {loadingError && <p role="alert" className="form-error">{loadingError}</p>}
            {actionError && <p role="alert" className="form-error">{actionError}</p>}
            {!isLoadingMatches && !loadingError && matches.length === 0 && (
              <p className="muted">{t('candidate:dashboard.noMatches')}</p>
            )}
            {matches.length > 0 && (
              <ul className="interaction-list">
                {matches.map((match) => (
                  <li key={match.id} className="interaction-list__item">
                    <strong>{t('candidate:dashboard.opportunity', { id: match.vacancy_id })}</strong>
                    {match.state === 'closed' ? (
                      <p>{t('candidate:dashboard.matchClosed')}</p>
                    ) : match.contact_released && match.contact ? (
                      <p>
                        Contacto autorizado: {match.contact.name} ·{' '}
                        <a href={`mailto:${match.contact.email}`}>{match.contact.email}</a>
                      </p>
                    ) : (
                      <div>
                        <p>{t('candidate:dashboard.mutualPending')}</p>
                        <button
                          className="btn btn--primary"
                          type="button"
                          disabled={savingMatchId === match.id}
                          onClick={() => void handleReleaseContact(match.id)}
                        >
                          {savingMatchId === match.id ? t('candidate:dashboard.saving') : t('candidate:dashboard.authorizeContact')}
                        </button>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}

      {activeTab === 'role-cards' && (
        <div role="tabpanel">
          <RoleCardsComparison accessToken={session?.accessToken} />
        </div>
      )}

      {activeTab === 'oportunidades' && (
        <div role="tabpanel">
          <CandidateOpportunitiesBoard accessToken={session?.accessToken} />
        </div>
      )}
    </section>
  )
}
