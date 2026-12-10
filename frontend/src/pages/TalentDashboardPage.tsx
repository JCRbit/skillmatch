import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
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
import { listCandidateCompanyInterests, listCandidateMatches, releaseMatchContact, type CandidateIncomingInterestRecord, type MatchRecord } from '../api/interactions'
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
        setError('No hay una sesión autenticada disponible.')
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
                : 'No se pudieron cargar las skills.',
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
              : 'No se pudo cargar el perfil.',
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
  }, [accessToken])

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
      setError('No hay una sesión autenticada disponible.')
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

      setSuccess('Perfil guardado correctamente.')
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'No se pudo guardar el perfil.',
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
      setVisibilityError('No hay una sesión autenticada disponible.')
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
      setVisibilitySuccess('Preferencias de visibilidad guardadas correctamente.')
    } catch (err) {
      setVisibilityError(
        err instanceof Error
          ? err.message
          : 'No se pudo guardar la visibilidad.',
      )
    } finally {
      setIsSavingVisibility(false)
    }
  }

  async function handleSkillSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!accessToken) {
      setSkillError('No hay una sesión autenticada disponible.')
      return
    }

    const name = skillName.trim()

    if (!name) {
      setSkillError('Introduce el nombre de la skill.')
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

        setSkillSuccess('Skill actualizada correctamente.')
      } else {
        const createdSkill = await createCandidateSkill(
          { name, level: skillLevel },
          accessToken,
        )

        setSkills((current) => [...current, createdSkill])
        setSkillSuccess('Skill añadida correctamente.')
      }

      setSkillName('')
      setSkillLevel('beginner')
      setEditingSkillId(null)
    } catch (err) {
      setSkillError(
        err instanceof Error ? err.message : 'No se pudo guardar la skill.',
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
      setSkillError('No hay una sesión autenticada disponible.')
      return
    }

    if (!window.confirm('¿Quieres eliminar esta skill?')) {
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

      setSkillSuccess('Skill eliminada correctamente.')
    } catch (err) {
      setSkillError(
        err instanceof Error ? err.message : 'No se pudo eliminar la skill.',
      )
    } finally {
      setDeletingSkillId(null)
    }
  }

  const [matches, setMatches] = useState<MatchRecord[]>([])
  const [companyInterests, setCompanyInterests] = useState<CandidateIncomingInterestRecord[]>([])
  const [activeTab, setActiveTab] = useState<'oportunidades' | 'role-cards' | 'matches' | 'perfil'>('oportunidades')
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

    Promise.all([listCandidateMatches(token), listCandidateCompanyInterests(token)])
      .then(([result, incoming]) => {
        if (active) {
          setLoadingError(null)
          setMatches(result)
          setCompanyInterests(incoming)
        }
      })
      .catch(() => {
        if (active) {
          setLoadingError('No se pudieron cargar tus matches. Inténtalo de nuevo.')
        }
      })
      .finally(() => {
        if (active) setIsFetchingMatches(false)
      })

    return () => {
      active = false
    }
  }, [session?.accessToken, activeTab])

  const isLoadingMatches = Boolean(session?.accessToken) && isFetchingMatches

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
        'No se pudo liberar el contacto. Actualiza la lista e inténtalo de nuevo.',
      )
    } finally {
      setSavingMatchId(null)
    }
  }

  if (isLoading) {
    return (
      <section className="dashboard-card" aria-busy="true">
        <p role="status">Cargando tu perfil...</p>
      </section>
    )
  }

  const tabs = [
    { id: 'oportunidades', label: 'Oportunidades' },
    { id: 'role-cards', label: 'Role Cards' },
    { id: 'matches', label: 'Matches y solicitudes' },
    { id: 'perfil', label: 'Mi perfil' },
  ] as const

  return (
    <section className="dashboard-card">
      <p className="eyebrow">Espacio protegido · Rol Talento</p>
      <h1>Panel del Talento</h1>
      <p className="lead">
        Sesión activa como <strong>{session?.email}</strong>. Gestiona tu perfil, compara tus competencias y explora oportunidades.
      </p>

      <nav className="tab-nav" aria-label="Secciones del panel de talento">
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
          <h2>{profile ? 'Mi perfil' : profileLoadError ? 'Mi perfil' : 'Crear perfil'}</h2>
          {(() => {
            const checks = [Boolean(profile?.display_name), Boolean(profile?.summary), Boolean(profile?.city), (profile?.languages?.length ?? 0) > 0, skills.length > 0, profile?.visibility?.discoverable !== undefined]
            const done = checks.filter(Boolean).length
            const pct = Math.round((done / checks.length) * 100)
            return (
              <div className="info-card" aria-label="Progreso del perfil">
                <p><strong>Completitud del perfil:</strong> {pct}%</p>
                <div className="progress" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} aria-label="Completitud del perfil">
                  <div className="progress__bar" style={{ width: `${pct}%` }} />
                </div>
                <p className="muted">Completa nombre, descripción, ciudad, idiomas, skills y visibilidad.</p>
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
          <nav className="talent-profile-actions" aria-label="Acciones adicionales del perfil">
            <Link to="/talento/proyectos" className="btn btn--primary">
              Mis proyectos y evidencias
            </Link>{' '}
            <Link to="/talento/entrevista" className="btn btn--secondary">
              Practicar entrevista
            </Link>
          </nav>
        </div>
      )}

      {activeTab === 'matches' && (
        <div role="tabpanel">
          <section className="interaction-panel" aria-labelledby="candidate-matches-heading">
            <h2 id="candidate-matches-heading">Matches y solicitudes</h2>
            <p>El contacto de la empresa solo se comparte cuando tú lo autorizas para ese match.</p>
            {isLoadingMatches && <p role="status">Cargando matches...</p>}
            {loadingError && <p role="alert" className="form-error">{loadingError}</p>}
            {actionError && <p role="alert" className="form-error">{actionError}</p>}
            {!isLoadingMatches && !loadingError && matches.length === 0 && (
              <p className="muted">Aún no tienes matches mutuos. Cuando una empresa también muestre interés, aparecerán aquí.</p>
            )}
            {matches.length > 0 && (
              <ul className="interaction-list">
                {matches.map((match) => (
                  <li key={match.id} className="interaction-list__item">
                    <strong>Oportunidad #{match.vacancy_id}</strong>
                    {match.state === 'closed' ? (
                      <p>Match cerrado. El contacto ya no está disponible.</p>
                    ) : match.contact_released && match.contact ? (
                      <p>
                        Contacto autorizado: {match.contact.name} ·{' '}
                        <a href={`mailto:${match.contact.email}`}>{match.contact.email}</a>
                      </p>
                    ) : (
                      <div>
                        <p>Hay interés mutuo. La empresa aún no puede ver tus datos de contacto.</p>
                        <button
                          className="btn btn--primary"
                          type="button"
                          disabled={savingMatchId === match.id}
                          onClick={() => void handleReleaseContact(match.id)}
                        >
                          {savingMatchId === match.id ? 'Guardando...' : 'Autorizar compartir mi contacto'}
                        </button>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}
            {companyInterests.length > 0 && (
              <section aria-labelledby="company-interest-heading">
                <h3 id="company-interest-heading">Interés de empresas</h3>
                <p className="muted">Una empresa ha mostrado interés en estas ofertas. Su identidad y contacto se mantienen ocultos hasta que haya interés mutuo y autorices compartir tus datos.</p>
                <ul className="interaction-list">
                  {companyInterests.map((interest) => (
                    <li key={interest.vacancy_id} className="interaction-list__item">
                      <strong>{interest.vacancy_title}</strong>
                      <p>La empresa está interesada en tu perfil. Si tú también muestras interés en la oferta, se creará un match.</p>
                    </li>
                  ))}
                </ul>
              </section>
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
