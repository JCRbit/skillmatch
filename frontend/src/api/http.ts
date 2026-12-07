import { API_V1_URL } from './client'

/**
 * Error de una petición a la API con un mensaje ya redactado para la persona usuaria.
 *
 * El `detail` del backend está en inglés y puede variar, así que no se muestra tal cual: se
 * traduce por `code` estable (RFC 9457) o por estado HTTP.
 */
export class ApiError extends Error {
  readonly status: number
  readonly code: string | null

  constructor(message: string, status: number, code: string | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

export function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401
}

const NETWORK_MESSAGE =
  'No se pudo conectar con el servidor. Comprueba tu conexión e inténtalo de nuevo.'

const CODE_MESSAGES: Record<string, string> = {
  candidate_profile_not_found:
    'Todavía no tienes un perfil de candidato. Créalo antes de aportar proyectos.',
  evidence_canonical_id_conflict:
    'Este proyecto ya tiene una señal para esa competencia. Elige otra o retira la existente.',
  evidence_canonical_skill_not_found: 'La competencia elegida no existe en la taxonomía de SkillMatch.',
}

const STATUS_MESSAGES: Record<number, string> = {
  401: 'Tu sesión ha caducado. Vuelve a iniciar sesión.',
  403: 'No tienes permiso para realizar esta acción.',
  404: 'El elemento no existe o ya no está disponible.',
  409: 'La acción entra en conflicto con el estado actual. Recarga e inténtalo de nuevo.',
}

const FIELD_LABELS: Record<string, string> = {
  name: 'nombre',
  description: 'descripción',
  role: 'rol',
  stack: 'stack',
  source_type: 'tipo de fuente',
  source_url: 'enlace de la fuente',
  project_date: 'fecha',
  canonical_id: 'competencia',
  matched_term: 'término detectado',
  note: 'nota',
}

interface ProblemBody {
  code?: unknown
  errors?: unknown
}

/** Nombres (en español) de los campos que el backend rechazó en un error de validación. */
function invalidFieldLabels(errors: unknown): string[] {
  if (!Array.isArray(errors)) return []

  const labels = new Set<string>()
  for (const entry of errors) {
    const loc = (entry as { loc?: unknown } | null)?.loc
    if (!Array.isArray(loc)) continue
    // `loc` es p. ej. ["body", "stack", 2]: el campo es el último elemento de texto.
    const field = [...loc].reverse().find((part): part is string => typeof part === 'string')
    if (field && field in FIELD_LABELS) labels.add(FIELD_LABELS[field])
  }
  return [...labels]
}

function describeProblem(status: number, body: ProblemBody): string {
  const code = typeof body.code === 'string' ? body.code : null

  if (code && code in CODE_MESSAGES) return CODE_MESSAGES[code]

  if (code === 'validation_error') {
    const fields = invalidFieldLabels(body.errors)
    return fields.length > 0
      ? `Revisa estos campos: ${fields.join(', ')}.`
      : 'Algún dato enviado no es válido. Revísalo e inténtalo de nuevo.'
  }

  if (status in STATUS_MESSAGES) return STATUS_MESSAGES[status]
  if (status >= 500) return 'El servidor ha tenido un problema. Inténtalo de nuevo en unos minutos.'
  return `No se pudo completar la acción (${status}).`
}

function isProblemBody(value: unknown): value is ProblemBody {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

async function toApiError(response: Response): Promise<ApiError> {
  let parsed: unknown
  try {
    parsed = await response.json()
  } catch {
    // Cuerpo vacío o que no es JSON: basta con el estado HTTP.
  }

  const body: ProblemBody = isProblemBody(parsed) ? parsed : {}
  const code = typeof body.code === 'string' ? body.code : null
  return new ApiError(describeProblem(response.status, body), response.status, code)
}

interface RequestOptions {
  method: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  accessToken: string
  body?: unknown
  signal?: AbortSignal
}

/**
 * Petición JSON autenticada a `/api/v1`. Lanza {@link ApiError} si falla (red incluida).
 *
 * La autorización real la hace el servidor; el token solo identifica a quien llama.
 */
export async function apiRequest<T>(path: string, options: RequestOptions): Promise<T> {
  const headers: Record<string, string> = {
    Accept: 'application/json',
    Authorization: `Bearer ${options.accessToken}`,
  }
  const init: RequestInit = { method: options.method, headers, signal: options.signal }

  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(options.body)
  }

  let response: Response
  try {
    response = await fetch(`${API_V1_URL}${path}`, init)
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') throw err
    throw new ApiError(NETWORK_MESSAGE, 0, 'network_error')
  }

  if (!response.ok) throw await toApiError(response)
  if (response.status === 204) return undefined as T

  try {
    return (await response.json()) as T
  } catch {
    throw new ApiError(
      'El servidor ha devuelto una respuesta no válida. Inténtalo de nuevo.',
      response.status,
      'invalid_response',
    )
  }
}
