import { apiRequest } from './http'
import type { components } from './schema'

export type CandidateMatchRead = components['schemas']['CandidateMatchRead']
export type VacancyMatchRead = components['schemas']['VacancyMatchRead']
export type MatchRunRead = components['schemas']['MatchRunRead']
export type MatchFitCardRead = components['schemas']['MatchFitCardRead']
export type MatchRequirementRead = components['schemas']['MatchRequirementRead']
export type MatchRequirementEvidenceRead =
  components['schemas']['MatchRequirementEvidenceRead']
export type EvidenceCoverageRead = components['schemas']['EvidenceCoverageRead']
export type FitState = components['schemas']['FitState']
export type RequirementKind = components['schemas']['RequirementKind']

interface Pagination {
  offset?: number
  limit?: number
}

interface MatchingOptions {
  accessToken?: string | null
}

function requireToken(accessToken?: string | null): string {
  if (!accessToken) {
    throw new Error('Necesitas iniciar sesión para consultar el encaje.')
  }
  return accessToken
}

function paginationQuery({ offset = 0, limit = 20 }: Pagination): string {
  const params = new URLSearchParams({
    offset: String(offset),
    limit: String(limit),
  })
  return `?${params.toString()}`
}

/** Lista candidatos seudonimizados y sus fichas para una vacante propia. */
export function listCandidatesForVacancy(
  vacancyId: number,
  { accessToken }: MatchingOptions,
  pagination: Pagination = {},
): Promise<CandidateMatchRead[]> {
  return apiRequest(
    `/matches/vacancies/${vacancyId}/candidates${paginationQuery(pagination)}`,
    { method: 'GET', accessToken: requireToken(accessToken) },
  )
}

/** Lista vacantes abiertas con sus fichas para el perfil del candidato autenticado. */
export function listVacanciesForCandidate(
  { accessToken }: MatchingOptions,
  pagination: Pagination = {},
): Promise<VacancyMatchRead[]> {
  return apiRequest(`/matches/me/vacancies${paginationQuery(pagination)}`, {
    method: 'GET',
    accessToken: requireToken(accessToken),
  })
}

/** Ejecuta o reutiliza el matching de una vacante para el candidato autenticado. */
export function runMatchForCandidate(
  vacancyId: number,
  { accessToken }: MatchingOptions,
  recompute = false,
): Promise<MatchRunRead> {
  const query = recompute ? '?recompute=true' : ''
  return apiRequest(`/matches/me/vacancies/${vacancyId}/run${query}`, {
    method: 'POST',
    accessToken: requireToken(accessToken),
  })
}

/** Ejecuta o reutiliza el matching de un candidato para una vacante propia. */
export function runMatchForCompany(
  vacancyId: number,
  candidateId: number,
  { accessToken }: MatchingOptions,
  recompute = false,
): Promise<MatchRunRead> {
  const query = recompute ? '?recompute=true' : ''
  return apiRequest(
    `/matches/vacancies/${vacancyId}/candidates/${candidateId}/run${query}`,
    {
      method: 'POST',
      accessToken: requireToken(accessToken),
    },
  )
}

/** Recupera una ejecución histórica autorizada y su estado de vigencia. */
export function getMatchRun(
  runId: number,
  { accessToken }: MatchingOptions,
): Promise<MatchRunRead> {
  return apiRequest(`/matches/runs/${runId}`, {
    method: 'GET',
    accessToken: requireToken(accessToken),
  })
}

export type NextStepRead = components['schemas']['NextStepRead']
export type NextStepsPlanRead = components['schemas']['NextStepsPlanRead']

/** Obtiene el plan de siguientes pasos para una vacante (solo perfil propio del candidato). */
export function getMyVacancyNextSteps(
  vacancyId: number,
  { accessToken }: MatchingOptions,
  signal?: AbortSignal,
): Promise<NextStepsPlanRead> {
  return apiRequest(`/candidates/me/vacancies/${vacancyId}/next-steps`, {
    method: 'GET',
    accessToken: requireToken(accessToken),
    signal,
  })
}
