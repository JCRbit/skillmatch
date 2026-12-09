// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { listCandidatesForVacancy } from '../api/matching'
import type { CandidateMatchRead } from '../api/matching'
import { listCompanyVacancies } from '../api/vacancies'
import {
  createCompanyInterest,
  withdrawCompanyInterest,
} from '../api/interactions'
import type { CompanyVacancyRead } from '../api/vacancies'
import i18n from '../i18n'
import { CompanyVacancyMatching } from './CompanyVacancyMatching'

vi.mock('../api/matching', () => ({
  listCandidatesForVacancy: vi.fn(),
}))

vi.mock('../api/vacancies', () => ({
  listCompanyVacancies: vi.fn(),
}))

vi.mock('../api/interactions', () => ({
  createCompanyInterest: vi.fn(),
  withdrawCompanyInterest: vi.fn(),
}))

const vacancies: CompanyVacancyRead[] = [
  {
    id: 101,
    company_id: 7,
    title: 'Backend Python Junior',
    description: 'APIs REST con FastAPI.',
    seniority: 'junior',
    location: 'Madrid',
    work_mode: 'hybrid',
    contract_type: 'full_time',
    salary_min: 24000,
    salary_max: 29000,
    salary_currency: 'EUR',
    essential_skills: ['Python'],
    desirable_skills: ['PostgreSQL'],
    status: 'open',
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
  },
  {
    id: 102,
    company_id: 7,
    title: 'Frontend React Junior',
    description: 'Interfaces accesibles con React.',
    seniority: 'junior',
    location: 'Remoto',
    work_mode: 'remote',
    contract_type: 'full_time',
    salary_min: 23000,
    salary_max: 28000,
    salary_currency: 'EUR',
    essential_skills: ['React'],
    desirable_skills: [],
    status: 'open',
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
  },
]

const candidateMatches: CandidateMatchRead[] = [
  {
    candidate_id: 12,
    profile: {
      display_name: 'Candidato #12',
      summary: 'Perfil junior especializado en desarrollo backend.',
      city: 'Madrid',
      languages: ['Español', 'Inglés'],
      skills: [{ name: 'Python', level: 'intermediate' }],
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
]

afterEach(async () => {
  cleanup()
  vi.clearAllMocks()
  await i18n.changeLanguage('es')
})

describe('CompanyVacancyMatching', () => {
  it('loads company vacancies and selects the first open vacancy', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue(vacancies)
    vi.mocked(listCandidatesForVacancy).mockResolvedValue(candidateMatches)

    render(<CompanyVacancyMatching accessToken="token-1" />)

    expect(await screen.findByText(/Perfil seudonimizado #12/)).toBeDefined()
    fireEvent.click(screen.getByRole('button', { name: 'Ver detalle' }))
    expect(listCompanyVacancies).toHaveBeenCalledWith('token-1')
    expect(listCandidatesForVacancy).toHaveBeenCalledWith(
      101,
      { accessToken: 'token-1' },
      { offset: 0, limit: 20 },
    )
  })

  it('allows the company to express interest in a candidate', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue(vacancies)
    vi.mocked(listCandidatesForVacancy).mockResolvedValue(candidateMatches)
    vi.mocked(createCompanyInterest).mockResolvedValue({} as never)

    render(<CompanyVacancyMatching accessToken="token-1" />)

    await screen.findByText(/Perfil seudonimizado #12/)

    fireEvent.click(screen.getByRole('button', { name: 'Expresar interés' }))

    await waitFor(() => {
      expect(createCompanyInterest).toHaveBeenCalledWith(
        'token-1',
        101,
        12,
      )
    })

    expect(
      await screen.findByRole('button', { name: 'Retirar interés' }),
    ).toBeDefined()
  })

  it('allows the company to withdraw its interest in a candidate', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue(vacancies)
    vi.mocked(listCandidatesForVacancy).mockResolvedValue(candidateMatches)
    vi.mocked(createCompanyInterest).mockResolvedValue({} as never)
    vi.mocked(withdrawCompanyInterest).mockResolvedValue({} as never)

    render(<CompanyVacancyMatching accessToken="token-1" />)

    await screen.findByText(/Perfil seudonimizado #12/)

    fireEvent.click(screen.getByRole('button', { name: 'Expresar interés' }))

    await screen.findByRole('button', { name: 'Retirar interés' })

    fireEvent.click(screen.getByRole('button', { name: 'Retirar interés' }))

    await waitFor(() => {
      expect(withdrawCompanyInterest).toHaveBeenCalledWith(
        'token-1',
        101,
        12,
      )
    })

    expect(
      await screen.findByRole('button', { name: 'Expresar interés' }),
    ).toBeDefined()
  })

  it('shows an error when expressing interest fails', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue(vacancies)
    vi.mocked(listCandidatesForVacancy).mockResolvedValue(candidateMatches)
    vi.mocked(createCompanyInterest).mockRejectedValue(
      new Error('No se pudo actualizar el interés.'),
    )

    render(<CompanyVacancyMatching accessToken="token-1" />)

    await screen.findByText(/Perfil seudonimizado #12/)

    fireEvent.click(screen.getByRole('button', { name: 'Expresar interés' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'No se pudo actualizar el interés.',
    )

    expect(
      screen.getByRole('button', { name: 'Expresar interés' }),
    ).toBeDefined()
  })

  it('reloads company vacancies when refreshKey changes', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue(vacancies)
    vi.mocked(listCandidatesForVacancy).mockResolvedValue(candidateMatches)

    const { rerender } = render(
      <CompanyVacancyMatching accessToken="token-1" refreshKey={0} />,
    )

    await screen.findByText('Candidato #12')

    expect(listCompanyVacancies).toHaveBeenCalledTimes(1)

    rerender(
      <CompanyVacancyMatching accessToken="token-1" refreshKey={1} />,
    )

    await waitFor(() => {
      expect(listCompanyVacancies).toHaveBeenCalledTimes(2)
    })
  })

  it('loads candidates again when another vacancy is selected', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue(vacancies)
    vi.mocked(listCandidatesForVacancy).mockResolvedValue(candidateMatches)

    render(<CompanyVacancyMatching accessToken="token-1" />)

    await screen.findByText('Candidato #12')

    fireEvent.change(screen.getByLabelText('Seleccionar vacante para consultar encajes'), {
      target: { value: '102' },
    })

    await waitFor(() => {
      expect(listCandidatesForVacancy).toHaveBeenLastCalledWith(
        102,
        { accessToken: 'token-1' },
        { offset: 0, limit: 20 },
      )
    })
  })

  it('shows pseudonymized profile data and the requirement fit card', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue(vacancies)
    vi.mocked(listCandidatesForVacancy).mockResolvedValue(candidateMatches)

    render(<CompanyVacancyMatching accessToken="token-1" />)

    expect(await screen.findByText(/Perfil seudonimizado #12/)).toBeDefined()
    fireEvent.click(screen.getByRole('button', { name: 'Ver detalle' }))
    expect(await screen.findByText('Perfil junior especializado en desarrollo backend.')).toBeDefined()
    expect(screen.getByText('Madrid')).toBeDefined()
    expect(screen.getByText('Español, Inglés')).toBeDefined()
    expect(screen.getByText('Python · intermediate')).toBeDefined()
    expect(screen.getByText('Ficha de encaje por requisito')).toBeDefined()
    expect(screen.getByText('Proyecto API REST')).toBeDefined()

    expect(screen.queryByText('Identidad privada')).toBeNull()
    expect(screen.queryByText('privado@example.com')).toBeNull()
    expect(screen.queryByText('https://github.com/privado')).toBeNull()
  })

  it('shows an empty state when the company has no vacancies', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue([])

    render(<CompanyVacancyMatching accessToken="token-1" />)

    expect(
      await screen.findByText(/Todavía no tienes vacantes/i),
    ).toBeDefined()
    expect(listCandidatesForVacancy).not.toHaveBeenCalled()
  })

  it('shows a message when the company has no open vacancies', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue([
      { ...vacancies[0], status: 'closed' },
    ])

    render(<CompanyVacancyMatching accessToken="token-1" />)

    expect(
      await screen.findByText(/No tienes vacantes abiertas/i),
    ).toBeDefined()
    expect(listCandidatesForVacancy).not.toHaveBeenCalled()
  })

  it('renders an error when loading company vacancies fails', async () => {
    vi.mocked(listCompanyVacancies).mockRejectedValue(
      new Error('Error al cargar las vacantes'),
    )

    render(<CompanyVacancyMatching accessToken="token-1" />)

    expect(await screen.findByRole('alert')).toBeDefined()
    expect(screen.getByText('Error al cargar las vacantes')).toBeDefined()
  })

  it('renders an error when loading candidate matches fails', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue(vacancies)
    vi.mocked(listCandidatesForVacancy).mockRejectedValue(
      new Error('Error al cargar candidatos'),
    )

    render(<CompanyVacancyMatching accessToken="token-1" />)

    expect(await screen.findByRole('alert')).toBeDefined()
    expect(screen.getByText('Error al cargar candidatos')).toBeDefined()
  })

  it('renders key labels in English', async () => {
    vi.mocked(listCompanyVacancies).mockResolvedValue(vacancies)
    vi.mocked(listCandidatesForVacancy).mockResolvedValue(candidateMatches)
    await i18n.changeLanguage('en')

    render(<CompanyVacancyMatching accessToken="token-1" />)

    expect(await screen.findByText(/Pseudonymized profile #12/)).toBeDefined()
    expect(screen.getByRole('button', { name: 'View detail' })).toBeDefined()
    expect(screen.getByLabelText('Select vacancy to review fit')).toBeDefined()
  })
})
