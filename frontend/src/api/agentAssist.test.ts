import { afterEach, describe, expect, it, vi } from 'vitest'
import { generateProfileAssistance } from './agentAssist'

function jsonResponse(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('agent assist API (A-07)', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('genera sugerencias y borrador con autenticación Bearer', async () => {
    const response = {
      suggestions: [],
      cover_letter_draft: 'Hola, soy Ana.',
      sources: ['profile'],
      disclaimer: 'Contenido basado en datos declarados.',
    }

    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockImplementation(async () => jsonResponse(response))

    await expect(generateProfileAssistance('test-token')).resolves.toEqual(response)

    const [url, options] = fetchMock.mock.calls[0]

    expect(url).toBe(
      'http://localhost:8000/api/v1/agent-assist/profile-assistance',
    )
    expect(options?.method).toBe('POST')
    expect(new Headers(options?.headers).get('Authorization'))
      .toBe('Bearer test-token')
    expect(options?.body).toBeUndefined()
  })
})
