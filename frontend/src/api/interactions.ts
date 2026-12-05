import type { components } from './schema'
import { apiRequest } from './http'

export type MatchRecord = components['schemas']['MatchRead']
export type InterestRecord = components['schemas']['InterestRead']

export function listCandidateMatches(accessToken: string): Promise<MatchRecord[]> {
  return apiRequest<MatchRecord[]>('/candidates/me/matches', { method: 'GET', accessToken })
}

export function releaseMatchContact(accessToken: string, matchId: number): Promise<MatchRecord> {
  return apiRequest<MatchRecord>(`/candidates/me/matches/${matchId}/release-contact`, {
    method: 'POST',
    accessToken,
  })
}

export function listCompanyMatches(accessToken: string): Promise<MatchRecord[]> {
  return apiRequest<MatchRecord[]>('/companies/me/matches', { method: 'GET', accessToken })
}

export function listCompanyInterests(accessToken: string): Promise<InterestRecord[]> {
  return apiRequest<InterestRecord[]>('/companies/me/interests', { method: 'GET', accessToken })
}

export type InterestResponse = components['schemas']['InterestResponse']

export function createCompanyInterest(
  accessToken: string,
  vacancyId: number,
  candidateId: number,
): Promise<InterestResponse> {
  return apiRequest<InterestResponse>('/companies/me/interests', {
    method: 'POST',
    accessToken,
    body: { vacancy_id: vacancyId, candidate_id: candidateId },
  })
}


export function listCandidateInterests(accessToken: string): Promise<InterestRecord[]> {
  return apiRequest<InterestRecord[]>('/candidates/me/interests', { method: 'GET', accessToken })
}

export function createCandidateInterest(
  accessToken: string,
  vacancyId: number,
): Promise<{ interest: InterestRecord; match: MatchRecord | null }> {
  return apiRequest<{ interest: InterestRecord; match: MatchRecord | null }>(
    '/candidates/me/interests',
    {
      method: 'POST',
      accessToken,
      body: { vacancy_id: vacancyId },
    },
  )
}

export function withdrawCandidateInterest(
  accessToken: string,
  vacancyId: number,
): Promise<InterestRecord> {
  return apiRequest<InterestRecord>(`/candidates/me/interests/${vacancyId}`, {
    method: 'DELETE',
    accessToken,
  })
}
