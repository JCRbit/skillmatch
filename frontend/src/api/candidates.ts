import type { components } from './schema'

export type CandidateProfile = components['schemas']['CandidateProfileRead']
export type CandidateProfileCreate = components['schemas']['CandidateProfileCreate']
export type CandidateProfileUpdate = components['schemas']['CandidateProfileUpdate']
export type CandidatePreferences = components['schemas']['PreferencesRead']
export type CandidatePreferencesUpdate = components['schemas']['PreferencesUpdate']
export type CandidateVisibility = components['schemas']['VisibilityRead']
export type CandidateVisibilityUpdate = components['schemas']['VisibilityUpdate']
export type CandidateSkill = components['schemas']['SkillRead']
export type CandidateSkillCreate = components['schemas']['SkillCreate']
export type CandidateSkillUpdate = components['schemas']['SkillUpdate']
export type ConsentPurpose = components['schemas']['ConsentPurpose']
export type CandidateConsent = components['schemas']['ConsentRead']
export type CandidateConsents = components['schemas']['ConsentsRead']
export type CandidateConsentUpdate = components['schemas']['ConsentUpdate']
export type CandidateCrossFunctionalDeclaration =
  components['schemas']['CrossFunctionalDeclarationRead']
export type CandidateCrossFunctionalDeclarationUpdate =
  components['schemas']['CrossFunctionalDeclarationUpdate']

interface ProblemDetails {
  code?: string
  title?: string
  detail?: string
}

export class CandidateApiError extends Error {
  public readonly status: number
  public readonly code?: string

  constructor(message: string, status: number, code?: string) {
    super(message)
    this.name = 'CandidateApiError'
    this.status = status
    this.code = code
  }
}

const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'
const API_V1_URL = `${API_BASE_URL}/api/v1`

async function request<T>(
  path: string,
  accessToken: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Authorization', `Bearer ${accessToken}`)

  if (init.body !== undefined) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_V1_URL}${path}`, {
    ...init,
    headers,
  })

  if (!response.ok) {
    let problem: ProblemDetails = {}

    try {
      problem = (await response.json()) as ProblemDetails
    } catch {
      // La respuesta puede no contener JSON válido.
    }

    throw new CandidateApiError(
      problem.detail ?? problem.title ?? 'Ha ocurrido un error en la solicitud',
      response.status,
      problem.code,
    )
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

function jsonBody(payload: unknown): string {
  return JSON.stringify(payload)
}

export function getCandidateProfile(accessToken: string): Promise<CandidateProfile> {
  return request('/candidates/me', accessToken)
}

export function createCandidateProfile(
  payload: CandidateProfileCreate,
  accessToken: string,
): Promise<CandidateProfile> {
  return request('/candidates/me', accessToken, {
    method: 'POST',
    body: jsonBody(payload),
  })
}

export function updateCandidateProfile(
  payload: CandidateProfileUpdate,
  accessToken: string,
): Promise<CandidateProfile> {
  return request('/candidates/me', accessToken, {
    method: 'PATCH',
    body: jsonBody(payload),
  })
}

export function updateCandidatePreferences(
  payload: CandidatePreferencesUpdate,
  accessToken: string,
): Promise<CandidatePreferences> {
  return request('/candidates/me/preferences', accessToken, {
    method: 'PUT',
    body: jsonBody(payload),
  })
}

export function updateCandidateVisibility(
  payload: CandidateVisibilityUpdate,
  accessToken: string,
): Promise<CandidateVisibility> {
  return request('/candidates/me/visibility', accessToken, {
    method: 'PUT',
    body: jsonBody(payload),
  })
}

export function listCandidateSkills(accessToken: string): Promise<CandidateSkill[]> {
  return request('/candidates/me/skills', accessToken)
}

export function createCandidateSkill(
  payload: CandidateSkillCreate,
  accessToken: string,
): Promise<CandidateSkill> {
  return request('/candidates/me/skills', accessToken, {
    method: 'POST',
    body: jsonBody(payload),
  })
}

export function updateCandidateSkill(
  skillId: number | string,
  payload: CandidateSkillUpdate,
  accessToken: string,
): Promise<CandidateSkill> {
  return request(`/candidates/me/skills/${encodeURIComponent(String(skillId))}`, accessToken, {
    method: 'PATCH',
    body: jsonBody(payload),
  })
}

export function deleteCandidateSkill(
  skillId: number | string,
  accessToken: string,
): Promise<void> {
  return request(
    `/candidates/me/skills/${encodeURIComponent(String(skillId))}`,
    accessToken,
    { method: 'DELETE' },
  )
}

export function listCandidateConsents(accessToken: string): Promise<CandidateConsents> {
  return request('/candidates/me/consents', accessToken)
}

export function setCandidateConsent(
  purpose: ConsentPurpose,
  payload: CandidateConsentUpdate,
  accessToken: string,
): Promise<CandidateConsent> {
  return request(`/candidates/me/consents/${purpose}`, accessToken, {
    method: 'PUT',
    body: jsonBody(payload),
  })
}

export function getCandidateCrossFunctionalDeclaration(
  accessToken: string,
): Promise<CandidateCrossFunctionalDeclaration | null> {
  return request('/candidates/me/cross-functional-declaration', accessToken)
}

export function saveCandidateCrossFunctionalDeclaration(
  payload: CandidateCrossFunctionalDeclarationUpdate,
  accessToken: string,
): Promise<CandidateCrossFunctionalDeclaration> {
  return request('/candidates/me/cross-functional-declaration', accessToken, {
    method: 'PUT',
    body: jsonBody(payload),
  })
}