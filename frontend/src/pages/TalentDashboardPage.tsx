import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import {
  CandidateApiError,
  createCandidateProfile,
  createCandidateSkill,
  deleteCandidateSkill,
  getCandidateProfile,
  listCandidateSkills,
  updateCandidateProfile,
  updateCandidateSkill,
  updateCandidateVisibility,
  type CandidateProfile,
  type CandidateSkill,
} from '../api/candidates'
import { useAuth } from '../context/useAuth'

export function TalentDashboardPage() {
  const { session } = useAuth()
  const accessToken = session?.accessToken

  const [profile, setProfile] = useState<CandidateProfile | null>(null)
  const [skills, setSkills] = useState<CandidateSkill[]>([])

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

  if (isLoading) {
    return (
      <section className="dashboard-card" aria-busy="true">
        <p role="status">Cargando tu perfil...</p>
      </section>
    )
  }

  if (error && !profile && displayName === '') {
    return (
      <section className="dashboard-card">
        <p className="eyebrow">Espacio protegido • Rol Talento</p>
        <h1>Panel del Talento</h1>
        <p className="form-error" role="alert">{error}</p>
      </section>
    )
  }

  return (
    <section className="dashboard-card">
      <p className="eyebrow">Espacio protegido • Rol Talento</p>
      <h1>{profile ? 'Mi perfil' : 'Crear perfil'}</h1>

      <p className="lead">
        Sesión activa como <strong>{session?.email}</strong>. Completa tus datos
        para construir tu perfil profesional en SkillMatch.
      </p>

      <form className="auth-form" onSubmit={handleSubmit}>
        <label className="field">
          Nombre público
          <input
            type="text"
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            maxLength={80}
            minLength={1}
            required
            autoComplete="nickname"
          />
        </label>

        <label className="field">
          Descripción
          <textarea
            value={summary}
            onChange={(event) => setSummary(event.target.value)}
            maxLength={2000}
            rows={5}
            placeholder="Cuéntanos brevemente tu perfil profesional"
          />
        </label>

        <label className="field">
          Ciudad
          <input
            type="text"
            value={city}
            onChange={(event) => setCity(event.target.value)}
            maxLength={100}
            placeholder="Ej. Madrid"
          />
        </label>

        <label className="field">
          Idiomas
          <input
            type="text"
            value={languages}
            onChange={(event) => setLanguages(event.target.value)}
            placeholder="es, en"
          />
          <span className="muted">
            Introduce códigos ISO 639 separados por comas (por ejemplo, es, en).
          </span>
        </label>

        {error && <p className="form-error" role="alert">{error}</p>}
        {success && <p role="status">{success}</p>}

        <button
          className="btn btn--primary"
          type="submit"
          disabled={isSaving}
        >
          {isSaving
            ? 'Guardando...'
            : profile
              ? 'Guardar cambios'
              : 'Crear perfil'}
        </button>
      </form>

      {profile && (
        <section aria-labelledby="visibility-heading">
          <h2 id="visibility-heading">Control de visibilidad</h2>

          <p className="muted">
            Decide qué información de tu perfil puede mostrarse a las empresas.
          </p>

          <form className="auth-form" onSubmit={handleVisibilitySubmit}>
            <label className="field">
              <input
                type="checkbox"
                checked={discoverable}
                onChange={(event) => setDiscoverable(event.target.checked)}
                disabled={isSavingVisibility}
              />
              Permitir que las empresas descubran mi perfil
            </label>

            <label className="field">
              <input
                type="checkbox"
                checked={showLocation}
                onChange={(event) => setShowLocation(event.target.checked)}
                disabled={isSavingVisibility}
              />
              Mostrar mi ubicación
            </label>

            {visibilityError && (
              <p className="form-error" role="alert">{visibilityError}</p>
            )}

            {visibilitySuccess && (
              <p role="status">{visibilitySuccess}</p>
            )}

            <button
              className="btn btn--primary"
              type="submit"
              disabled={isSavingVisibility}
            >
              {isSavingVisibility ? 'Guardando...' : 'Guardar visibilidad'}
            </button>
          </form>
        </section>
      )}

      {profile && (
        <section aria-labelledby="skills-heading">
          <h2 id="skills-heading">Mis skills</h2>

          <p className="muted">
            Añade las tecnologías y competencias que declaras conocer.
            El nivel es una autodeclaración, no una evaluación automática.
          </p>

          {isLoadingSkills && <p role="status">Cargando skills...</p>}

          {!isLoadingSkills && skills.length === 0 && (
            <p>Aún no has añadido ninguna skill.</p>
          )}

          {skills.length > 0 && (
            <ul>
              {skills.map((skill) => (
                <li key={skill.id}>
                  <strong>{skill.name}</strong>
                  {' — '}
                  {skill.level === 'beginner'
                    ? 'Principiante'
                    : skill.level === 'intermediate'
                      ? 'Intermedio'
                      : 'Avanzado'}

                  <button
                    type="button"
                    className="btn"
                    onClick={() => handleEditSkill(skill)}
                    disabled={isSavingSkill || deletingSkillId !== null}
                  >
                    Editar
                  </button>

                  <button
                    type="button"
                    className="btn"
                    onClick={() => void handleDeleteSkill(skill.id)}
                    disabled={isSavingSkill || deletingSkillId !== null}
                  >
                    {deletingSkillId === skill.id
                      ? 'Eliminando...'
                      : 'Eliminar'}
                  </button>
                </li>
              ))}
            </ul>
          )}

          <h3>{editingSkillId !== null ? 'Editar skill' : 'Añadir skill'}</h3>

          <form className="auth-form" onSubmit={handleSkillSubmit}>
            <label className="field">
              Nombre de la skill
              <input
                type="text"
                value={skillName}
                onChange={(event) => setSkillName(event.target.value)}
                maxLength={100}
                required
                placeholder="Ej. Python"
              />
            </label>

            <label className="field">
              Nivel declarado
              <select
                value={skillLevel}
                onChange={(event) =>
                  setSkillLevel(event.target.value as CandidateSkill['level'])
                }
              >
                <option value="beginner">Principiante</option>
                <option value="intermediate">Intermedio</option>
                <option value="advanced">Avanzado</option>
              </select>
            </label>

            {skillError && (
              <p className="form-error" role="alert">{skillError}</p>
            )}

            {skillSuccess && <p role="status">{skillSuccess}</p>}

            <button
              className="btn btn--primary"
              type="submit"
              disabled={isSavingSkill || deletingSkillId !== null}
            >
              {isSavingSkill
                ? 'Guardando...'
                : editingSkillId !== null
                  ? 'Guardar skill'
                  : 'Añadir skill'}
            </button>

            {editingSkillId !== null && (
              <button
                className="btn"
                type="button"
                onClick={handleCancelSkillEdit}
                disabled={isSavingSkill}
              >
                Cancelar edición
              </button>
            )}
          </form>
        </section>
      )}
      <p>
        <Link to="/talento/proyectos" className="btn btn--primary">
          Mis proyectos y evidencias
        </Link>
      </p>
    </section>
  )
}
