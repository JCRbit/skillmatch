// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { CandidateNextStepsPanel } from './CandidateNextStepsPanel'
import { getMyVacancyNextSteps } from '../api/matching'

vi.mock('../api/matching', () => ({
  getMyVacancyNextSteps: vi.fn(),
}))

const mockedGetNextSteps = vi.mocked(getMyVacancyNextSteps)

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('CandidateNextStepsPanel', () => {
  it('shows loading state while fetching', () => {
    mockedGetNextSteps.mockReturnValue(new Promise(() => {}))

    render(<MemoryRouter><CandidateNextStepsPanel vacancyId={101} accessToken="token-1" /></MemoryRouter>)

    expect(screen.getByText('Cargando siguientes pasos...')).toBeDefined()
  })

  it('renders next steps on success', async () => {
    mockedGetNextSteps.mockResolvedValue({
      vacancy_id: 101,
      rule_version: 'f10-next-steps-v1',
      fit_card_rule_version: 'M-01-v1',
      requested_step_count: 3,
      is_complete: true,
      steps: [
        {
          step_id: 'step-1',
          requirement: 'FastAPI',
          requirement_kind: 'essential_skill',
          previous_state: 'pending',
          action: 'Realiza una pequeña actividad práctica que demuestre FastAPI.',
          rationale: 'La ficha no encuentra evidencia para este requisito.',
          evidence_to_generate: 'Un proyecto pequeño con FastAPI.',
        },
      ],
    })

    render(<MemoryRouter><CandidateNextStepsPanel vacancyId={101} accessToken="token-1" /></MemoryRouter>)

    expect(await screen.findByText('Mi siguiente paso profesional')).toBeDefined()
    expect(screen.getByText(/Realiza una pequeña/)).toBeDefined()
    expect(screen.getAllByText(/FastAPI/).length).toBeGreaterThan(0)
    expect(screen.getByText(/Evidencia que puedes generar/)).toBeDefined()
    expect(screen.getByText(/no son una/i)).toBeDefined()
    expect(screen.getByRole('link', { name: 'Añadir evidencia' }).getAttribute('href')).toBe('/talento/proyectos')
  })

  it('renders empty state when there are no steps', async () => {
    mockedGetNextSteps.mockResolvedValue({
      vacancy_id: 101,
      rule_version: 'f10-next-steps-v1',
      fit_card_rule_version: 'M-01-v1',
      requested_step_count: 3,
      is_complete: false,
      steps: [],
    })

    render(<MemoryRouter><CandidateNextStepsPanel vacancyId={101} accessToken="token-1" /></MemoryRouter>)

    expect(await screen.findByText('No hay pasos sugeridos para esta vacante ahora mismo.')).toBeDefined()
  })

  it('renders error state and allows retry', async () => {
    mockedGetNextSteps.mockRejectedValueOnce(new Error('Error de red'))
    mockedGetNextSteps.mockResolvedValueOnce({
      vacancy_id: 101,
      rule_version: 'f10-next-steps-v1',
      fit_card_rule_version: 'M-01-v1',
      requested_step_count: 3,
      is_complete: false,
      steps: [],
    })

    render(<MemoryRouter><CandidateNextStepsPanel vacancyId={101} accessToken="token-1" /></MemoryRouter>)

    expect(await screen.findByRole('alert')).toBeDefined()
    expect(screen.getByText('Error de red')).toBeDefined()
    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))
    expect(await screen.findByText('No hay pasos sugeridos para esta vacante ahora mismo.')).toBeDefined()
    expect(mockedGetNextSteps).toHaveBeenCalledTimes(2)
  })

  it('ignores stale responses when vacancy changes', async () => {
    let resolveFirst!: (value: unknown) => void
    const first = new Promise((resolve) => { resolveFirst = resolve })
    mockedGetNextSteps.mockImplementation((vacancyId: number) => {
      if (vacancyId === 101) return first as Promise<never>
      return Promise.resolve({
        vacancy_id: 202,
        rule_version: 'f10-next-steps-v1',
        fit_card_rule_version: 'M-01-v1',
        requested_step_count: 3,
        is_complete: true,
        steps: [{
          step_id: 'step-2',
          requirement: 'Docker',
          requirement_kind: 'desirable_skill',
          previous_state: 'partial',
          action: 'Completa y valida la evidencia existente para Docker.',
          rationale: 'Ya existe una habilidad declarada.',
          evidence_to_generate: 'Un proyecto con Docker.',
        }],
      })
    })

    const { rerender } = render(<MemoryRouter><CandidateNextStepsPanel vacancyId={101} accessToken="token-1" /></MemoryRouter>)
    rerender(<MemoryRouter><CandidateNextStepsPanel vacancyId={202} accessToken="token-1" /></MemoryRouter>)

    expect(await screen.findByText(/Completa y valida la evidencia existente para Docker/)).toBeDefined()
    resolveFirst({
      vacancy_id: 101,
      rule_version: 'f10-next-steps-v1',
      fit_card_rule_version: 'M-01-v1',
      requested_step_count: 3,
      is_complete: true,
      steps: [{
        step_id: 'step-old',
        requirement: 'FastAPI',
        requirement_kind: 'essential_skill',
        previous_state: 'pending',
        action: 'Acción antigua de FastAPI',
        rationale: 'old',
        evidence_to_generate: 'old',
      }],
    })
    await Promise.resolve()
    expect(screen.queryByText('Acción antigua de FastAPI')).toBeNull()
    expect(screen.getAllByText(/Docker/).length).toBeGreaterThan(0)
  })
})
