import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  createCandidateProfile,
  createCandidateSkill,
  deleteCandidateSkill,
  getCandidateProfile,
  listCandidateConsents,
  listCandidateSkills,
  setCandidateConsent,
  updateCandidatePreferences,
  updateCandidateProfile,
  updateCandidateSkill,
  updateCandidateVisibility,
} from './candidates'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('candidates API (F-02)', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('obtiene el perfil propio con autenticación Bearer', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockImplementation(async () => jsonResponse({ display_name: 'Ada' }))

    await getCandidateProfile('test-token')

    const [url, options] = fetchMock.mock.calls[0]

    expect(url).toBe('http://localhost:8000/api/v1/candidates/me')
    expect(new Headers(options?.headers).get('Authorization'))
      .toBe('Bearer test-token')
  })

  it('crea y actualiza el perfil con los métodos HTTP correspondientes', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockImplementation(async () => jsonResponse({ display_name: 'Ada' }))

    await createCandidateProfile({ display_name: 'Ada' }, 'token')

    expect(fetchMock.mock.calls[0][1]).toEqual(
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ display_name: 'Ada' }),
      }),
    )

    await updateCandidateProfile({ summary: 'Junior developer' }, 'token')

    expect(fetchMock.mock.calls[1][1]).toEqual(
      expect.objectContaining({
        method: 'PATCH',
        body: JSON.stringify({ summary: 'Junior developer' }),
      }),
    )
  })

  it('reemplaza preferencias y actualiza visibilidad', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockImplementation(async () => jsonResponse({}))

    const preferences = {
      work_modes: [],
      contract_types: [],
      preferred_locations: [],
      interests: [],
    }

    await updateCandidatePreferences(preferences, 'token')

    expect(fetchMock.mock.calls[0][0])
      .toBe('http://localhost:8000/api/v1/candidates/me/preferences')
    expect(fetchMock.mock.calls[0][1]).toEqual(
      expect.objectContaining({
        method: 'PUT',
        body: JSON.stringify(preferences),
      }),
    )

    const visibility = { discoverable: true, show_location: false }
    await updateCandidateVisibility(visibility, 'token')

    expect(fetchMock.mock.calls[1][0])
      .toBe('http://localhost:8000/api/v1/candidates/me/visibility')
    expect(fetchMock.mock.calls[1][1]).toEqual(
      expect.objectContaining({
        method: 'PUT',
        body: JSON.stringify(visibility),
      }),
    )
  })

  it('declara, consulta, actualiza y elimina skills', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockImplementation(async () => jsonResponse({ id: 12, name: 'Python' }))

    await listCandidateSkills('token')

    expect(fetchMock.mock.calls[0][0])
      .toBe('http://localhost:8000/api/v1/candidates/me/skills')

    await createCandidateSkill({ name: 'Python', level: 'beginner' }, 'token')

    expect(fetchMock.mock.calls[1][1]).toEqual(
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({ name: 'Python', level: 'beginner' }),
      }),
    )

    await updateCandidateSkill(12, { level: 'intermediate' }, 'token')

    expect(fetchMock.mock.calls[2][0])
      .toBe('http://localhost:8000/api/v1/candidates/me/skills/12')
    expect(fetchMock.mock.calls[2][1]).toEqual(
      expect.objectContaining({
        method: 'PATCH',
        body: JSON.stringify({ level: 'intermediate' }),
      }),
    )

    fetchMock.mockImplementation(async () => new Response(null, { status: 204 }))
    await deleteCandidateSkill(12, 'token')

    expect(fetchMock.mock.calls[3][0])
      .toBe('http://localhost:8000/api/v1/candidates/me/skills/12')
    expect(fetchMock.mock.calls[3][1]).toEqual(
      expect.objectContaining({ method: 'DELETE' }),
    )
  })

  it('consulta y actualiza consentimientos', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockImplementation(async () => jsonResponse({ consents: [] }))

    await listCandidateConsents('token')

    expect(fetchMock.mock.calls[0][0])
      .toBe('http://localhost:8000/api/v1/candidates/me/consents')

    await setCandidateConsent('discovery', { granted: true }, 'token')

    expect(fetchMock.mock.calls[1][0])
      .toBe('http://localhost:8000/api/v1/candidates/me/consents/discovery')
    expect(fetchMock.mock.calls[1][1]).toEqual(
      expect.objectContaining({
        method: 'PUT',
        body: JSON.stringify({ granted: true }),
      }),
    )
  })

  it('conserva el código y el estado de los errores Problem Details', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async () =>
      jsonResponse(
        {
          title: 'Candidate profile not found',
          detail: 'No existe un perfil para este usuario',
          status: 404,
          code: 'candidate_profile_not_found',
        },
        404,
      ),
    )

    await expect(getCandidateProfile('token')).rejects.toMatchObject({
      name: 'CandidateApiError',
      status: 404,
      code: 'candidate_profile_not_found',
      message: 'No existe un perfil para este usuario',
    })
  })

  it('usa un mensaje alternativo si la respuesta de error no contiene JSON', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async () =>
      new Response('Error', { status: 500 }),
    )

    await expect(getCandidateProfile('token')).rejects.toMatchObject({
        name: 'CandidateApiError',
        status: 500,
        message: 'Ha ocurrido un error en la solicitud',
    })
  })
})