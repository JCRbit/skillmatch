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
