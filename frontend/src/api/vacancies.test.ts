import { afterEach, describe, expect, it, vi } from 'vitest'
import { createCompanyVacancy } from './vacancies'

afterEach(() => {
  vi.restoreAllMocks()
})

describe('createCompanyVacancy (F-03)', () => {
  it('envia el payload exacto del contrato B-04 a /api/v1/jobs', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      ok: true,
      json: async () => ({
        id: 1,
        company_id: 10,
        created_at: '2026-11-21T03:00:00Z',
        updated_at: '2026-11-21T03:00:00Z',
        title: 'Backend Python Junior',
        description: 'Desarrollo de APIs REST con FastAPI y PostgreSQL.',
        seniority: 'junior',
        location: 'Madrid',
        work_mode: 'hybrid',
        contract_type: 'full_time',
        salary_min: 24000,
        salary_max: 28000,
        salary_currency: 'EUR',
        essential_skills: ['Python', 'SQL'],
        desirable_skills: ['Docker'],
        status: 'open',
      }),
    } as Response)

    const payload = {
      title: 'Backend Python Junior',
      description: 'Desarrollo de APIs REST con FastAPI y PostgreSQL.',
      seniority: 'junior' as const,
      location: 'Madrid',
      work_mode: 'hybrid' as const,
      contract_type: 'full_time' as const,
      salary_min: 24000,
      salary_max: 28000,
      salary_currency: 'EUR',
      essential_skills: ['Python', 'SQL'],
      desirable_skills: ['Docker'],
      status: 'open' as const,
    }

    const result = await createCompanyVacancy(payload, 'token-empresa')

    expect(result.id).toBe(1)
    expect(fetchSpy).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/jobs',
      expect.objectContaining({
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: 'Bearer token-empresa',
        },
        body: JSON.stringify(payload),
      }),
    )
  })
})
