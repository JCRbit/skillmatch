// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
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
  {
    id: 102,
    company_id: 8,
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
    status: 'open',
    created_at: '2026-12-01T00:00:00Z',
    updated_at: '2026-12-01T00:00:00Z',
  },
]

afterEach(() => {
  cleanup()
})

describe('CandidateOpportunitiesBoard', () => {
  it('renders open vacancies and filters by work mode', async () => {
    const fetcher = vi.fn().mockResolvedValue(sampleVacancies)
    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    expect(await screen.findByText('Backend Python Junior')).toBeDefined()
    expect(screen.getByText('Frontend React Junior')).toBeDefined()

    const select = screen.getByLabelText('Filtrar por modalidad')
    fireEvent.change(select, { target: { value: 'remote' } })

    expect(screen.getByText('Frontend React Junior')).toBeDefined()
    expect(screen.queryByText('Backend Python Junior')).toBeNull()
  })

  it('offers the RAG chat from each open vacancy card', async () => {
    const fetcher = vi.fn().mockResolvedValue([sampleVacancies[0]])
    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    await screen.findByText('Backend Python Junior')
    fireEvent.click(screen.getByText('Preguntar sobre esta vacante'))

    expect(screen.getByLabelText('Tu pregunta')).toBeDefined()
    expect(screen.getByText(/respuestas se basan en su descripción y requisitos publicados/i)).toBeDefined()
  })

  it('toggles local interest state and updates aria-pressed and status feedback', async () => {
    const fetcher = vi.fn().mockResolvedValue([sampleVacancies[0]])
    render(<CandidateOpportunitiesBoard accessToken="token-1" fetcher={fetcher} />)

    const button = await screen.findByRole('button', { name: /Expresar inter/i })
    expect(button.getAttribute('aria-pressed')).toBe('false')

    fireEvent.click(button)
    expect(button.getAttribute('aria-pressed')).toBe('true')
    expect(screen.getByRole('status')).toBeDefined()

    fireEvent.click(button)
    await waitFor(() => {
      expect(button.getAttribute('aria-pressed')).toBe('false')
    })
  })

  it('renders empty state when no vacancies match filter', async () => {
    const fetcher = vi.fn().mockResolvedValue([sampleVacancies[0]])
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
  })
})
