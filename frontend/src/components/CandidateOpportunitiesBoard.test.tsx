// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { VacancyMatchRead } from '../api/matching'
import { CandidateOpportunitiesBoard } from './CandidateOpportunitiesBoard'

vi.mock('../api/interactions', () => ({
  listCandidateInterests: vi.fn().mockResolvedValue([]),
  createCandidateInterest: vi.fn().mockResolvedValue({ interest: { vacancy_id: 101, state: 'active' }, match: null }),
  withdrawCandidateInterest: vi.fn().mockResolvedValue({ vacancy_id: 101, state: 'withdrawn' }),
}))

const sampleMatches: VacancyMatchRead[] = [
  {
    vacancy: {
      vacancy_id: 101,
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
    },
    match: {
      run_id: 501,
      candidate_id: 12,
      vacancy_id: 101,
      rule_version: 'M-01-v1',
      run_at: '2026-12-01T10:00:00Z',
      is_stale: false,
      fit_card: {
        candidate_id: 12,
        vacancy_id: 101,
        rule_version: 'M-01-v1',
        essential_results: [
          {
            kind: 'essential_skill',
            requirement: 'Python',
            state: 'covered',
            source: 'confirmed_evidence',
            rule_version: 'M-01-v1',
            evidences: [
              {
                source: 'confirmed_evidence',
                label: 'Proyecto API REST',
                detail: 'Implementación con FastAPI.',
              },
            ],
            explanation: 'La competencia está respaldada por un proyecto.',
          },
        ],
        desirable_results: [],
        objective_results: [],
        evidence_coverage: {
          numerator: 1,
          denominator: 1,
          ratio: 1,
        },
      },
    },
  },
  {
    vacancy: {
      vacancy_id: 102,
      title: 'Frontend React Junior',
      description: 'Interfaces accesibles con React y TypeScript.',
      seniority: 'junior',
      location: 'Remoto',
      work_mode: 'remote',
      contract_type: 'full_time',
      salary_min: 23000,
      salary_max: 28000,
      salary_currency: 'EUR',
      essential_skills: ['React', 'TypeScript'],
      desirable_skills: [],
    },
    match: {
      run_id: 502,
      candidate_id: 12,
      vacancy_id: 102,
      rule_version: 'M-01-v1',
      run_at: '2026-12-01T10:00:00Z',
      is_stale: false,
      fit_card: {
        candidate_id: 12,
        vacancy_id: 102,
        rule_version: 'M-01-v1',
        essential_results: [],
        desirable_results: [],
        objective_results: [],
        evidence_coverage: {
          numerator: 0,
          denominator: 0,
          ratio: null,
        },
      },
    },
  },
]

afterEach(() => {
  cleanup()
})

describe('CandidateOpportunitiesBoard', () => {
  it('renders matched vacancies and filters by work mode', async () => {
    const fetcher = vi.fn().mockResolvedValue(sampleMatches)

    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    expect(await screen.findByText('Backend Python Junior')).toBeDefined()
    expect(screen.getByText('Frontend React Junior')).toBeDefined()

    fireEvent.change(screen.getByLabelText('Filtrar por modalidad'), {
      target: { value: 'remote' },
    })

    expect(screen.getByText('Frontend React Junior')).toBeDefined()
    expect(screen.queryByText('Backend Python Junior')).toBeNull()
  })

  it('renders the requirement fit card for each vacancy match', async () => {
    const fetcher = vi.fn().mockResolvedValue([sampleMatches[0]])

    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    fireEvent.click(await screen.findByRole('button', { name: /Ver detalle/i }))
    expect(await screen.findByText('Ficha de encaje por requisito')).toBeDefined()
    expect(screen.getByText('Proyecto API REST')).toBeDefined()
    expect(screen.getByText('La competencia está respaldada por un proyecto.')).toBeDefined()
  })

  it('offers the RAG chat from each vacancy card', async () => {
    const fetcher = vi.fn().mockResolvedValue([sampleMatches[0]])

    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    await screen.findByText('Backend Python Junior')
    fireEvent.click(screen.getByRole('button', { name: /Ver detalle/i }))
    fireEvent.click(screen.getByText('Preguntar sobre esta vacante'))

    expect(screen.getByLabelText('Tu pregunta')).toBeDefined()
    expect(
      screen.getByText(/respuestas se basan en su descripción y requisitos publicados/i),
    ).toBeDefined()
  })

  it('toggles interest state via API and updates aria-pressed and status feedback', async () => {
    const fetcher = vi.fn().mockResolvedValue([sampleMatches[0]])
    const { createCandidateInterest, withdrawCandidateInterest } = await import('../api/interactions')

    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    const button = await screen.findByRole('button', { name: /Expresar interés/i })
    expect(button.getAttribute('aria-pressed')).toBe('false')

    fireEvent.click(button)
    await waitFor(() => expect(createCandidateInterest).toHaveBeenCalledWith('token-1', 101))
    await waitFor(() => expect(button.getAttribute('aria-pressed')).toBe('true'))
    expect(
      screen.getByText(/Has expresado interés en Backend Python Junior/i),
    ).toBeDefined()

    fireEvent.click(screen.getByRole('button', { name: /Retirar interés/i }))
    await waitFor(() => expect(withdrawCandidateInterest).toHaveBeenCalledWith('token-1', 101))
    await waitFor(() => expect(button.getAttribute('aria-pressed')).toBe('false'))
  })

  it('renders empty state when no vacancies match the filter', async () => {
    const fetcher = vi.fn().mockResolvedValue([sampleMatches[0]])

    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    await screen.findByText('Backend Python Junior')
    fireEvent.change(screen.getByLabelText('Filtrar por modalidad'), {
      target: { value: 'onsite' },
    })

    expect(
      screen.getByText('No hay oportunidades disponibles con el filtro seleccionado.'),
    ).toBeDefined()
  })

  it('renders error alert when fetcher rejects', async () => {
    const fetcher = vi.fn().mockRejectedValue(new Error('Error de red al cargar vacantes'))

    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    expect(await screen.findByRole('alert')).toBeDefined()
    expect(screen.getByText('Error de red al cargar vacantes')).toBeDefined()
    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeDefined()
  })

  it('retries loading after an error', async () => {
    const fetcher = vi
      .fn()
      .mockRejectedValueOnce(new Error('Error de red al cargar vacantes'))
      .mockResolvedValueOnce([sampleMatches[0]])

    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    expect(await screen.findByRole('alert')).toBeDefined()
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))

    expect(await screen.findByText('Backend Python Junior')).toBeDefined()
    expect(fetcher).toHaveBeenCalledTimes(2)
  })

  it('keeps vacancies visible when interest loading fails and recovers on retry', async () => {
    const fetcher = vi.fn().mockResolvedValue([sampleMatches[0]])
    const { listCandidateInterests } = await import('../api/interactions')

    vi.mocked(listCandidateInterests)
      .mockRejectedValueOnce(new Error('Error al consultar intereses'))
      .mockResolvedValueOnce([])

    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    expect(await screen.findByText('Backend Python Junior')).toBeDefined()
    expect(await screen.findByText(/Error al consultar intereses/)).toBeDefined()

    const interestButton = screen.getByRole('button', { name: /Expresar interés/i })
    expect(interestButton.getAttribute('disabled')).not.toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))

    await waitFor(() => {
      expect(screen.queryByRole('alert')).toBeNull()
      expect(interestButton.getAttribute('disabled')).toBeNull()
    })

    expect(screen.getByText('Backend Python Junior')).toBeDefined()
    expect(listCandidateInterests).toHaveBeenCalledTimes(2)
    expect(fetcher).toHaveBeenCalledTimes(2)
  })
})