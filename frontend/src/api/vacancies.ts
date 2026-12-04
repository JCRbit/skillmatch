import type { VacancyCreatePayload, VacancyRecord } from '../types/vacancy'
import { apiRequest } from './http'
import type { components } from './schema'

const API_BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000'
const API_V1_URL = `${API_BASE_URL}/api/v1`

export type CompanyVacancyRead = components['schemas']['VacancyRead']

async function readProblemDetail(response: Response, fallback: string): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string; title?: string }
    return body.detail || body.title || fallback
  } catch {
    return fallback
  }
}

export async function listOpenVacancies(accessToken?: string | null): Promise<VacancyRecord[]> {
  const headers: Record<string, string> = {}
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  const response = await fetch(`${API_V1_URL}/jobs/open`, { method: 'GET', headers })
  if (!response.ok) throw new Error(await readProblemDetail(response, 'No se pudieron cargar las vacantes'))
  return (await response.json()) as VacancyRecord[]
}

export async function listCompanyVacancies(accessToken?: string | null): Promise<VacancyRecord[]> {
  const headers: Record<string, string> = {}
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  const response = await fetch(`${API_V1_URL}/jobs`, { method: 'GET', headers })
  if (!response.ok) throw new Error(await readProblemDetail(response, 'No se pudieron cargar las vacantes'))
  return (await response.json()) as VacancyRecord[]
}
export async function createCompanyVacancy(payload: VacancyCreatePayload, accessToken?: string | null): Promise<VacancyRecord> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  const response = await fetch(`${API_V1_URL}/jobs`, { method: 'POST', headers, body: JSON.stringify(payload) })
  if (!response.ok) throw new Error(await readProblemDetail(response, 'No se pudo publicar la vacante'))
  return (await response.json()) as VacancyRecord
}

/** Lista las vacantes propias de la empresa autenticada. */
export function listCompanyVacancies(
  accessToken?: string | null,
): Promise<CompanyVacancyRead[]> {
  if (!accessToken) {
    throw new Error('Necesitas iniciar sesión para consultar tus vacantes.')
  }

  return apiRequest('/jobs', {
    method: 'GET',
    accessToken,
  })
}
