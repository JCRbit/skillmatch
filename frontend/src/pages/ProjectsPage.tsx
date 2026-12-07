import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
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
  const { t } = useTranslation(['candidate', 'common'])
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

          if (requestVersion !== projectMutationVersion.current && current.status === 'ready') {
            for (const project of current.projects) {
              merged.set(project.id, project)
            }
          }

          return { status: 'ready', projects: sortProjects([...merged.values()]) }
        })
      })
      .catch((error: unknown) => {
        if (cancelled) return

        if (isUnauthorized(error)) {
          logout()
        } else if (requestVersion === projectMutationVersion.current) {
          const message = error instanceof Error ? error.message : t('candidate:projectsPage.loadError')
          setList({ status: 'error', message })
        }
      })

    return () => {
      cancelled = true
    }
  }, [accessToken, reloadKey, logout, t])

  if (!accessToken) return null

  function reload() {
    setList({ status: 'loading' })
    setReloadKey((key) => key + 1)
  }

  async function handleCreate(payload: ProjectCreatePayload): Promise<void> {
    try {
      const created = await createProject(accessToken as string, payload)
      projectMutationVersion.current += 1
      setList((current) => ({
        status: 'ready',
        projects: sortProjects([created, ...(current.status === 'ready' ? current.projects : [])]),
      }))
      setSelectedId(created.id)
      setNotice(t('candidate:projectsPage.savedNotice'))
    } catch (error) {
      if (isUnauthorized(error)) logout()
      throw error
    }
  }

  const projects = list.status === 'ready' ? list.projects : []
  const selected = projects.find((p) => p.id === selectedId) ?? null

  return (
    <section className="dashboard-card projects-page">
      <p className="eyebrow">{t('candidate:projectsPage.eyebrow')}</p>
      <p>
        <Link to="/talento">{t('candidate:projectsPage.back')}</Link>
      </p>
      <h1>{t('candidate:projectsPage.title')}</h1>
      <p className="lead">{t('candidate:projectsPage.lead')}</p>

      <h2>{t('candidate:projectsPage.myProjects')}</h2>
      {list.status === 'loading' && <p role="status">{t('candidate:projectsPage.loading')}</p>}
      {list.status === 'error' && (
        <div>
          <p className="form-error" role="alert">
            {list.message}
          </p>
          <button type="button" className="btn btn--secondary" onClick={reload}>
            {t('common:retry')}
          </button>
        </div>
      )}
      {list.status === 'ready' && projects.length === 0 && (
        <p className="muted">{t('candidate:projectsPage.empty')}</p>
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
                    {project.role} · {formatProjectDate(project.project_date)} · {SOURCE_TYPE_LABELS[project.source_type]}
                    {link && (
                      <>
                        {' · '}
                        <a href={link} target="_blank" rel="noopener noreferrer nofollow">
                          {t('candidate:projectsPage.viewSource')}
                        </a>
                      </>
                    )}
                  </p>
                </div>
                <button
                  type="button"
                  className="btn btn--secondary"
                  aria-pressed={project.id === selectedId}
                  aria-label={t('candidate:projectsPage.reviewEvidenceAria', { name: project.name })}
                  onClick={() => {
                    setSelectedId(project.id)
                    setNotice(null)
                  }}
                >
                  {t('candidate:projectsPage.reviewEvidence')}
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

      <h2>{t('candidate:projectsPage.addProject')}</h2>
      <ProjectForm onSubmit={handleCreate} accessToken={accessToken} onPreviewGitHub={previewGitHubRepository} />
    </section>
  )
}
