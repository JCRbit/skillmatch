
import type { components } from './schema'
import { apiRequest } from './http'

export type MatchRecord = components['schemas']['MatchRead']
export type InterestRecord = components['schemas']['InterestRead']
export type InterestResponse = components['schemas']['InterestResponse']

export interface CompanyCandidateInterestRecord {
  candidate_id: number
  vacancy_id: number
  state: 'active'
  created_at: string
  updated_at: string
  profile: components['schemas']['CandidateProjection']
}

export interface CandidateIncomingInterestRecord {
  vacancy_id: number
  vacancy_title: string
  state: 'active' | 'withdrawn'
  created_at: string
}

export function listCandidateCompanyInterests(
  accessToken: string,
): Promise<CandidateIncomingInterestRecord[]> {
  return apiRequest<CandidateIncomingInterestRecord[]>(
    '/candidates/me/company-interests',
    { method: 'GET', accessToken },
  )
}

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

export function listCompanyCandidateInterests(
  accessToken: string,
): Promise<CompanyCandidateInterestRecord[]> {
  return apiRequest<CompanyCandidateInterestRecord[]>(
    '/companies/me/candidate-interests?limit=100',
    { method: 'GET', accessToken },
  )
}

export function createCompanyInterest(
  accessToken: string,
  vacancyId: number,
  candidateId: number,
): Promise<InterestResponse> {
  return apiRequest<InterestResponse>('/companies/me/interests', {
    method: 'POST',
    accessToken,
    body: {
      vacancy_id: vacancyId,
      candidate_id: candidateId,
    },
  })
}

export function withdrawCompanyInterest(
  accessToken: string,
  vacancyId: number,
  candidateId: number,
): Promise<InterestResponse> {
  return apiRequest<InterestResponse>(
    `/companies/me/interests?vacancy_id=${vacancyId}&candidate_id=${candidateId}`,
    {
      method: 'DELETE',
      accessToken,
    },
  )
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
