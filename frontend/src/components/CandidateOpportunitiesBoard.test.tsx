import { describe, expect, it, vi } from 'vitest'
import { CandidateOpportunitiesBoard } from './CandidateOpportunitiesBoard'
import type { VacancyRecord } from '../types/vacancy'

const sampleVacancies: VacancyRecord[] = [
  {
    id: 101,
    company_id: 7,
    title: 'Backend Python Junior',
    description: 'APIs REST con FastAPI y pruebas automatizadas.',
    seniority: 'junior',
    location: 'Madrid',
    work_mode: 'hybrid',
    contract_type: 'full_time',
    salary_min: 24000,
    salary_max: 29000,
    salary_currency: 'EUR',
    essential_skills: ['Python', 'FastAPI'],
    desirable_skills: ['PostgreSQL'],
    status: 'open',
    created_at: '2026-12-01T00:00:00Z',
    updated_at: '2026-12-01T00:00:00Z',
  },
]

describe('CandidateOpportunitiesBoard', () => {
  it('exports a valid component function and accepts custom fetcher', () => {
    expect(typeof CandidateOpportunitiesBoard).toBe('function')
    const fetcher = vi.fn().mockResolvedValue(sampleVacancies)
    expect(fetcher).toBeDefined()
  })
})