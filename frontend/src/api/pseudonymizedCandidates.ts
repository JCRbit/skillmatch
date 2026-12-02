import type { PseudonymizedCandidateProfile } from '../types/pseudonymizedCandidate'

const API_BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000'
const API_V1_URL = API_BASE_URL + '/api/v1'

function toStringArray(val: unknown): string[] {
  if (!Array.isArray(val)) return []
  return val
    .map((item) => {
      if (typeof item === 'string') return item.trim()
      if (item && typeof item === 'object') {
        const rec = item as Record<string, unknown>
        const label = rec.skill_name ?? rec.name ?? rec.title
        if (typeof label === 'string') return label.trim()
      }
      return ''
    })
    .filter((s) => s.length > 0)
}

export function sanitizePseudonymizedProfile(
  raw: unknown,
  fallbackId: number,
): PseudonymizedCandidateProfile | null {
  if (!raw || typeof raw !== 'object') return null
  const rec = raw as Record<string, unknown>
  const idVal =
    typeof rec.candidate_id === 'number'
      ? rec.candidate_id
      : typeof rec.id === 'number'
        ? rec.id
        : fallbackId
  return {
    candidate_id: idVal,
    role_track: typeof rec.role_track === 'string' ? rec.role_track : null,
    summary: typeof rec.summary === 'string' ? rec.summary : null,
    skills: toStringArray(rec.skills),
    evidences: toStringArray(rec.evidences),
    seniority: typeof rec.seniority === 'string' ? rec.seniority : null,
    availability: typeof rec.availability === 'string' ? rec.availability : null,
  }
}

export async function fetchPseudonymizedCandidate(
  candidateId: number,
  accessToken?: string | null,
): Promise<PseudonymizedCandidateProfile | null> {
  const headers: Record<string, string> = {}
  if (accessToken) headers.Authorization = 'Bearer ' + accessToken
  const response = await fetch(API_V1_URL + '/candidates/' + String(candidateId), {
    method: 'GET',
    headers,
  })
  if (response.status === 404) return null
  if (!response.ok) {
    throw new Error('No se pudo consultar el perfil seudonimizado (' + String(response.status) + ')')
  }
  const data: unknown = await response.json()
  return sanitizePseudonymizedProfile(data, candidateId)
}

export async function fetchPseudonymizedCandidatesBatch(
  candidateIds: number[],
  accessToken?: string | null,
): Promise<PseudonymizedCandidateProfile[]> {
  const uniqueIds = Array.from(
    new Set(candidateIds.filter((id) => Number.isInteger(id) && id > 0)),
  )
  const results = await Promise.all(
    uniqueIds.map((id) => fetchPseudonymizedCandidate(id, accessToken)),
  )
  return results.filter((item): item is PseudonymizedCandidateProfile => item !== null)
}
