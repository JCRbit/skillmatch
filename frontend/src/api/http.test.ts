import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, apiRequest, isUnauthorized } from './http'

afterEach(() => {
  vi.restoreAllMocks()
})

function mockResponse(status: number, body?: unknown): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => {
      if (body === undefined) throw new SyntaxError('sin cuerpo')
      return body
    },
  } as Response
}

async function failureOf(promise: Promise<unknown>): Promise<ApiError> {
  try {
    await promise
  } catch (error) {
    return error as ApiError
  }
  throw new Error('la petición debía fallar')
}

describe('apiRequest', () => {
  it('envía el token Bearer y el cuerpo JSON', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse(200, { ok: 1 }))

    const result = await apiRequest<{ ok: number }>('/cosas', {
      method: 'POST',
      accessToken: 'tok',
      body: { a: 1 },
    })

    expect(result.ok).toBe(1)
    expect(fetchSpy).toHaveBeenCalledWith('http://localhost:8000/api/v1/cosas', {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        Authorization: 'Bearer tok',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ a: 1 }),
    })
  })

  it('no envía Content-Type ni cuerpo en un GET', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse(200, []))

    await apiRequest('/cosas', { method: 'GET', accessToken: 'tok' })

    expect(fetchSpy).toHaveBeenCalledWith('http://localhost:8000/api/v1/cosas', {
      method: 'GET',
      headers: { Accept: 'application/json', Authorization: 'Bearer tok' },
    })
  })

  it('devuelve undefined en un 204', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse(204))

    expect(await apiRequest('/cosas/1', { method: 'DELETE', accessToken: 'tok' })).toBeUndefined()
  })

  it('traduce el code del backend a un mensaje en español', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      mockResponse(409, { code: 'evidence_canonical_id_conflict', detail: 'English detail' }),
    )

    const error = await failureOf(apiRequest('/x', { method: 'PATCH', accessToken: 't' }))

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(409)
    expect(error.code).toBe('evidence_canonical_id_conflict')
    expect(error.message).toContain('ya tiene una señal para esa competencia')
    expect(error.message).not.toContain('English')
  })

  it('lista los campos inválidos de un error de validación', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      mockResponse(422, {
        code: 'validation_error',
        errors: [
          { loc: ['body', 'stack', 2], msg: 'x', type: 'y' },
          { loc: ['body', 'project_date'], msg: 'x', type: 'y' },
          { loc: ['body', 'inventado'], msg: 'x', type: 'y' },
        ],
      }),
    )

    const error = await failureOf(apiRequest('/x', { method: 'POST', accessToken: 't' }))

    expect(error.message).toBe('Revisa estos campos: stack, fecha.')
  })

  it.each([
    [401, 'Tu sesión ha caducado'],
    [403, 'No tienes permiso'],
    [404, 'no existe'],
    [500, 'problema'],
    [418, '(418)'],
  ])('mensaje por estado HTTP %i aunque el cuerpo no sea JSON', async (status, fragment) => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse(status))

    const error = await failureOf(apiRequest('/x', { method: 'GET', accessToken: 't' }))

    expect(error.status).toBe(status)
    expect(error.message).toContain(fragment)
  })

  it('tolera un cuerpo de error JSON null', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse(400, null))

    const error = await failureOf(apiRequest('/x', { method: 'GET', accessToken: 't' }))

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(400)
    expect(error.code).toBeNull()
    expect(error.message).toContain('(400)')
  })

  it('tolera un cuerpo de error JSON que no es un objeto', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse(400, ['unexpected']))

    const error = await failureOf(apiRequest('/x', { method: 'GET', accessToken: 't' }))

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(400)
    expect(error.code).toBeNull()
  })

  it('usa el estado HTTP cuando el JSON de error esta malformado', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse(403, undefined))

    const error = await failureOf(apiRequest('/x', { method: 'GET', accessToken: 't' }))

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(403)
    expect(error.message).toContain('No tienes permiso')
  })

  it('convierte una respuesta exitosa sin JSON valido en invalid_response', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse(200, undefined))

    const error = await failureOf(apiRequest('/x', { method: 'GET', accessToken: 't' }))

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(200)
    expect(error.code).toBe('invalid_response')
    expect(error.message).toMatch(/respuesta no v.lida/)
  })

  it('acepta null como valor JSON valido en una respuesta exitosa', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(mockResponse(200, null))

    await expect(apiRequest<null>('/x', { method: 'GET', accessToken: 't' })).resolves.toBeNull()
  })

  it('convierte un fallo de red en ApiError con estado 0', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))

    const error = await failureOf(apiRequest('/x', { method: 'GET', accessToken: 't' }))

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(0)
    expect(error.code).toBe('network_error')
  })
})

describe('isUnauthorized', () => {
  it('solo es cierto para un ApiError 401', () => {
    expect(isUnauthorized(new ApiError('x', 401))).toBe(true)
    expect(isUnauthorized(new ApiError('x', 403))).toBe(false)
    expect(isUnauthorized(new Error('x'))).toBe(false)
  })
})
