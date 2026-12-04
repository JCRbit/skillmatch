import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { isUnauthorized } from '../api/http'
import { createProject, listProjects, previewGitHubRepository } from '../api/projects'
import { EvidenceReviewPanel } from '../components/EvidenceReviewPanel'
import { ProjectForm } from '../components/ProjectForm'
import { useAuth } from '../context/useAuth'
import type { Project, ProjectCreatePayload } from '../types/projects'
import { safeHttpUrl } from '../utils/evidence'
import { formatProjectDate, SOURCE_TYPE_LABELS, sortProjects } from '../utils/projectForm'

type ListState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'ready'; projects: Project[] }

export function ProjectsPage() {
  const { session, logout } = useAuth()
  const accessToken = session?.accessToken ?? null
  const projectMutationVersion = useRef(0)

  const [list, setList] = useState<ListState>({ status: 'loading' })
  const [reloadKey, setReloadKey] = useState(0)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    if (!accessToken) return

    let cancelled = false
    const requestVersion = projectMutationVersion.current

    listProjects(accessToken)
      .then((projects) => {
        if (cancelled) return

        setList((current) => {
          const merged = new Map(projects.map((project) => [project.id, project]))

          // Una creaci?n posterior a esta petici?n tiene prioridad.
          if (
            requestVersion !== projectMutationVersion.current &&
            current.status === 'ready'
          ) {
            for (const project of current.projects) {
              merged.set(project.id, project)
            }
          }

          return {
            status: 'ready',
            projects: sortProjects([...merged.values()]),
          }
        })
      })
      .catch((error: unknown) => {
        if (cancelled) return

        if (isUnauthorized(error)) {
          logout()
        } else if (requestVersion === projectMutationVersion.current) {
          const message =
            error instanceof Error
              ? error.message
              : 'No se pudieron cargar los proyectos.'

          setList({ status: 'error', message })
        }
      })

    return () => {
      cancelled = true
    }
  }, [accessToken, reloadKey, logout])

  if (!accessToken) return null

  function reload() {
    setList({ status: 'loading' })
    setReloadKey((key) => key + 1)
  }

  async function handleCreate(payload: ProjectCreatePayload): Promise<void> {
    try {
      const created = await createProject(accessToken as string, payload)

      // Invalida las respuestas de carga iniciadas antes de esta creaci?n.
      projectMutationVersion.current += 1

      setList((current) => ({
        status: 'ready',
        projects: sortProjects([created, ...(current.status === 'ready' ? current.projects : [])]),
      }))
      setSelectedId(created.id)
      setNotice('Proyecto guardado. Revisa las señales detectadas.')
    } catch (error) {
      if (isUnauthorized(error)) logout()
      throw error
    }
  }

  const projects = list.status === 'ready' ? list.projects : []
  const selected = projects.find((p) => p.id === selectedId) ?? null

  return (
    <section className="dashboard-card projects-page">
      <p className="eyebrow">Espacio protegido • Rol Talento</p>
      <p>
        <Link to="/talento">← Volver al panel</Link>
      </p>
      <h1>Mis proyectos y evidencias</h1>
      <p className="lead">
        Aporta un proyecto y revisa las competencias que detectamos en él. Tú decides qué señales
        se confirman, se corrigen o se retiran.
      </p>

      <h2>Mis proyectos</h2>
      {list.status === 'loading' && <p role="status">Cargando proyectos…</p>}
      {list.status === 'error' && (
        <div>
          <p className="form-error" role="alert">
            {list.message}
          </p>
          <button type="button" className="btn btn--secondary" onClick={reload}>
            Reintentar
          </button>
        </div>
      )}
      {list.status === 'ready' && projects.length === 0 && (
        <p className="muted">Todavía no has aportado ningún proyecto.</p>
      )}
      {projects.length > 0 && (
        <ul className="project-list">
          {projects.map((project) => {
            const link = safeHttpUrl(project.source_url)
            return (
              <li key={project.id} className="info-card project-card">
                <div>
                  <strong>{project.name}</strong>
                  <p className="muted">
                    {project.role} · {formatProjectDate(project.project_date)} ·{' '}
                    {SOURCE_TYPE_LABELS[project.source_type]}
                    {link && (
                      <>
                        {' · '}
                        <a href={link} target="_blank" rel="noopener noreferrer nofollow">
                          Ver fuente
                        </a>
                      </>
                    )}
                  </p>
                </div>
                <button
                  type="button"
                  className="btn btn--secondary"
                  aria-pressed={project.id === selectedId}
                  aria-label={`Revisar evidencias de ${project.name}`}
                  onClick={() => {
                    setSelectedId(project.id)
                    setNotice(null)
                  }}
                >
                  Revisar evidencias
                </button>
              </li>
            )
          })}
        </ul>
      )}

      {notice && (
        <p className="form-success" role="status">
          {notice}
        </p>
      )}

      {selected && (
        <EvidenceReviewPanel
          key={selected.id}
          project={selected}
          accessToken={accessToken}
          onUnauthorized={logout}
        />
      )}

      <h2>Añadir un proyecto</h2>
      <ProjectForm onSubmit={handleCreate} accessToken={accessToken} onPreviewGitHub={previewGitHubRepository} />
    </section>
  )
}
