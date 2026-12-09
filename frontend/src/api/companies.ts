import type { components } from './schema'

export type CompanyRecord = components['schemas']['CompanyRead']
export type CompanyCreatePayload = components['schemas']['CompanyCreate']
export type CompanyUpdatePayload = components['schemas']['CompanyUpdate']

const API_BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000'
const API_V1_URL = `${API_BASE_URL}/api/v1`

async function readProblemDetail(response: Response, fallback: string): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string; title?: string }
    return body.detail || body.title || fallback
  } catch {
    return fallback
  }
}

export async function getMyCompany(accessToken?: string | null): Promise<CompanyRecord | null> {
  const headers: Record<string, string> = {}
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  const response = await fetch(`${API_V1_URL}/companies/me`, { method: 'GET', headers })
  if (response.status === 404) return null
  if (!response.ok) throw new Error(await readProblemDetail(response, 'No se pudo cargar el perfil de empresa'))
  return (await response.json()) as CompanyRecord
}

export async function createMyCompany(payload: CompanyCreatePayload, accessToken?: string | null): Promise<CompanyRecord> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  const response = await fetch(`${API_V1_URL}/companies/me`, { method: 'POST', headers, body: JSON.stringify(payload) })
  if (!response.ok) throw new Error(await readProblemDetail(response, 'No se pudo crear el perfil de empresa'))
  return (await response.json()) as CompanyRecord
}

export async function updateMyCompany(
  payload: CompanyUpdatePayload,
  accessToken?: string | null,
): Promise<CompanyRecord> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  const response = await fetch(`${API_V1_URL}/companies/me`, {
    method: 'PATCH',
    headers,
    body: JSON.stringify(payload),
  })
  if (!response.ok) throw new Error(await readProblemDetail(response, 'No se pudo actualizar el perfil de empresa'))
  return (await response.json()) as CompanyRecord
}
