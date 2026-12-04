// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { createProject, listProjects } from '../api/projects'
import { AuthProvider } from '../context/AuthProvider'
import type { AuthSession } from '../types/auth'
import type { Project, ProjectWithEvidences } from '../types/projects'
import { ProjectsPage } from './ProjectsPage'

vi.mock('../api/projects', () => ({
  createProject: vi.fn(),
  listProjects: vi.fn(),
  previewGitHubRepository: vi.fn(),
}))

vi.mock('../components/EvidenceReviewPanel', () => ({
  EvidenceReviewPanel: ({ project }: { project: Project }) => (
    <div data-testid="selected-project">{project.name}</div>
  ),
}))

const mockedCreateProject = vi.mocked(createProject)
const mockedListProjects = vi.mocked(listProjects)

const session: AuthSession = {
  accessToken: 'interaction-test-token',
  tokenType: 'bearer',
  email: 'talento@example.test',
  role: 'talento',
}

const existingProject: Project = {
  id: 7,
  name: 'Proyecto existente',
  description: 'Descripción existente',
  role: 'Backend developer',
  stack: ['Python'],
  source_type: 'manual',
  source_url: null,
  project_date: '2026-10-01',
  created_at: '2026-10-01T10:00:00Z',
  updated_at: '2026-10-01T10:00:00Z',
}

const createdProject: ProjectWithEvidences = {
  ...existingProject,
  id: 8,
  name: 'Nuevo proyecto',
  description: 'API de gestión de tareas',
  role: 'Backend developer',
  stack: ['Python', 'FastAPI'],
  project_date: '2026-11-01',
  created_at: '2026-11-01T10:00:00Z',
  updated_at: '2026-11-01T10:00:00Z',
  evidences: [],
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/talento/proyectos']}>
      <AuthProvider initialSession={session}>
        <ProjectsPage />
      </AuthProvider>
    </MemoryRouter>,
  )
}

function deferred<T>() {
  let resolve!: (value: T) => void

  const promise = new Promise<T>((res) => {
    resolve = res
  })

  return { promise, resolve }
}

beforeEach(() => {
  vi.resetAllMocks()
})

afterEach(() => {
  cleanup()
})

describe('ProjectsPage interactions', () => {
  it('carga y muestra los proyectos al entrar', async () => {
    mockedListProjects.mockResolvedValue([existingProject])

    renderPage()

    expect(screen.getByRole('status').textContent).toContain('Cargando')

    expect(await screen.findByText('Proyecto existente')).toBeTruthy()
    expect(mockedListProjects).toHaveBeenCalledOnce()
    expect(mockedListProjects).toHaveBeenCalledWith('interaction-test-token')
  })

  it('muestra un error de carga y permite reintentar', async () => {
    mockedListProjects
      .mockRejectedValueOnce(new Error('Fallo temporal'))
      .mockResolvedValueOnce([existingProject])

    renderPage()

    expect(await screen.findByRole('alert')).toHaveProperty(
      'textContent',
      'Fallo temporal',
    )

    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))

    expect(await screen.findByText('Proyecto existente')).toBeTruthy()
    expect(mockedListProjects).toHaveBeenCalledTimes(2)
  })

  it('crea un proyecto, lo selecciona y envía el payload validado', async () => {
    mockedListProjects.mockResolvedValue([])
    mockedCreateProject.mockResolvedValue(createdProject)

    renderPage()

    expect(await screen.findByText((text) => text.includes('no has aportado') && text.includes('proyecto'))).toBeTruthy()

    fireEvent.change(document.querySelector<HTMLInputElement>('#project-name')!, {
      target: { value: '  Nuevo proyecto  ' },
    })
    fireEvent.change(document.querySelector<HTMLInputElement>('#project-role')!, {
      target: { value: ' Backend developer ' },
    })
    fireEvent.change(document.querySelector<HTMLTextAreaElement>('#project-description')!, {
      target: { value: ' API de gestión de tareas ' },
    })
    fireEvent.change(document.querySelector<HTMLInputElement>('#project-stack')!, {
      target: { value: 'Python, FastAPI' },
    })
    fireEvent.change(document.querySelector<HTMLInputElement>('#project-date')!, {
      target: { value: '2026-11-01' },
    })

    fireEvent.click(screen.getByRole('button', { name: 'Guardar proyecto' }))

    expect(await screen.findByTestId('selected-project')).toHaveProperty(
      'textContent',
      'Nuevo proyecto',
    )

    await waitFor(() => {
      expect(mockedCreateProject).toHaveBeenCalledOnce()
    })

    expect(mockedCreateProject).toHaveBeenCalledWith('interaction-test-token', {
      name: 'Nuevo proyecto',
      role: 'Backend developer',
      description: 'API de gestión de tareas',
      stack: ['Python', 'FastAPI'],
      source_type: 'manual',
      source_url: null,
      project_date: '2026-11-01',
    })

    expect(screen.getByRole('status').textContent).toContain('Proyecto guardado')
  })
  it('conserva el proyecto creado si la carga inicial responde despu?s', async () => {
    const initialLoad = deferred<Project[]>()

    mockedListProjects.mockReturnValue(initialLoad.promise)
    mockedCreateProject.mockResolvedValue(createdProject)

    renderPage()

    expect(screen.getByRole('status').textContent).toContain('Cargando')

    fireEvent.change(document.querySelector<HTMLInputElement>('#project-name')!, {
      target: { value: 'Nuevo proyecto' },
    })
    fireEvent.change(document.querySelector<HTMLInputElement>('#project-role')!, {
      target: { value: 'Backend developer' },
    })
    fireEvent.change(document.querySelector<HTMLTextAreaElement>('#project-description')!, {
      target: { value: 'API de gestion de tareas' },
    })
    fireEvent.change(document.querySelector<HTMLInputElement>('#project-stack')!, {
      target: { value: 'Python, FastAPI' },
    })
    fireEvent.change(document.querySelector<HTMLInputElement>('#project-date')!, {
      target: { value: '2026-11-01' },
    })

    fireEvent.click(screen.getByRole('button', { name: 'Guardar proyecto' }))

    // La creaci?n termina mientras la carga inicial sigue pendiente.
    expect(await screen.findByTestId('selected-project')).toHaveProperty(
      'textContent',
      'Nuevo proyecto',
    )

    expect(mockedCreateProject).toHaveBeenCalledOnce()

    // La petici?n antigua devuelve un proyecto preexistente.
    initialLoad.resolve([existingProject])

    expect(await screen.findByText('Proyecto existente')).toBeTruthy()
    expect(screen.getAllByText('Nuevo proyecto').length).toBeGreaterThan(0)

    // El proyecto nuevo sigue seleccionado.
    expect(screen.getByTestId('selected-project')).toHaveProperty(
      'textContent',
      'Nuevo proyecto',
    )

    expect(
      screen
        .getByRole('button', { name: 'Revisar evidencias de Nuevo proyecto' })
        .getAttribute('aria-pressed'),
    ).toBe('true')
  })

})
