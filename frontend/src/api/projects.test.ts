import { afterEach, describe, expect, it, vi } from 'vitest'
import { createProject, listEvidenceAudit, listEvidences, listProjects, reviewEvidence } from './projects'

afterEach(() => {
  vi.restoreAllMocks()
})

function okJson(body: unknown): Response {
  return { ok: true, status: 200, json: async () => body } as Response
}

describe('API de proyectos y evidencias', () => {
  it('lista los proyectos propios', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(okJson([]))

    await listProjects('tok')

    expect(fetchSpy).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/candidates/me/projects',
      expect.objectContaining({ method: 'GET' }),
    )
  })

  it('crea un proyecto con POST y el payload tal cual', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(okJson({ id: 7 }))
    const payload = {
      name: 'API de reservas',
      description: 'Backend con FastAPI',
      role: 'Backend',
      stack: ['Python'],
      source_type: 'github' as const,
      source_url: 'https://github.com/ejemplo/reservas',
      project_date: '2026-11-20',
    }

    await createProject('tok', payload)

    expect(fetchSpy).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/candidates/me/projects',
      expect.objectContaining({ method: 'POST', body: JSON.stringify(payload) }),
    )
  })

  it('lista las evidencias de un proyecto', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(okJson([]))

    await listEvidences('tok', 7)

    expect(fetchSpy).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/candidates/me/projects/7/evidences',
      expect.objectContaining({ method: 'GET' }),
    )
  })

  it('revisa una evidencia con PATCH sobre su propio recurso', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(okJson({ id: 3 }))

    await reviewEvidence('tok', 7, 3, { action: 'correct', canonical_id: 'javascript' })

    expect(fetchSpy).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/candidates/me/projects/7/evidences/3',
      expect.objectContaining({
        method: 'PATCH',
        body: JSON.stringify({ action: 'correct', canonical_id: 'javascript' }),
      }),
    )
  })
})


describe('API del historial de evidencias', () => {
  it('consulta el historial con GET y el token del candidato', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(okJson([]))

    const result = await listEvidenceAudit('token-auditoria', 7, 3)

    expect(result).toEqual([])
    expect(fetchSpy).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/candidates/me/projects/7/evidences/3/audit',
      expect.objectContaining({
        method: 'GET',
        headers: expect.objectContaining({
          Authorization: 'Bearer token-auditoria',
          Accept: 'application/json',
        }),
      }),
    )
  })
})
