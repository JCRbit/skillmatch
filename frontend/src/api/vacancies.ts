import type { VacancyCreatePayload, VacancyRecord } from '../types/vacancy'
const API_BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000'
const API_V1_URL = `${API_BASE_URL}/api/v1`
export async function listOpenVacancies(accessToken?: string | null): Promise<VacancyRecord[]> {
  const headers: Record<string, string> = {}
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  const response = await fetch(`${API_V1_URL}/jobs/open`, { method: 'GET', headers })
  if (!response.ok) throw new Error('No se pudieron cargar las vacantes')
  return (await response.json()) as VacancyRecord[]
}
export async function createCompanyVacancy(payload: VacancyCreatePayload, accessToken?: string | null): Promise<VacancyRecord> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  const response = await fetch(`${API_V1_URL}/jobs`, { method: 'POST', headers, body: JSON.stringify(payload) })
  if (!response.ok) throw new Error('No se pudo publicar la vacante')
  return (await response.json()) as VacancyRecord
}
