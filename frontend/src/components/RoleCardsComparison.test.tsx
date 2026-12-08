// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { evaluateRoleProfileCard, ROLE_PROFILES_V1 } from '../api/candidateMatching'
import type { CandidateEvidenceSnapshot, RoleProfileDefinition } from '../types/matching'
import i18n from '../i18n'
import { RoleCardsComparison } from './RoleCardsComparison'

const sampleProfiles: RoleProfileDefinition[] = [
  ROLE_PROFILES_V1[0],
  ROLE_PROFILES_V1[1],
  ROLE_PROFILES_V1[2],
]

afterEach(async () => {
  cleanup()
  await i18n.changeLanguage('es')
})

describe('evaluateRoleProfileCard', () => {
  it('distinguishes confirmed evidence, declared-only skills and gaps', () => {
    const snapshot: CandidateEvidenceSnapshot = {
      confirmedEvidenceSkills: ['sql'],
      evidenceLabelsBySkill: { sql: ['API Pedidos: SQL (PostgreSQL)'] },
      declaredSkills: ['sql', 'git', 'openapi'],
    }

    const evaluated = evaluateRoleProfileCard(ROLE_PROFILES_V1[0], snapshot)

    expect(evaluated.essentialConfirmedCount).toBe(1)
    expect(evaluated.essentialDeclaredOnlyCount).toBe(1)
    expect(evaluated.confirmedSkills).toEqual(['sql'])
    expect(evaluated.declaredOnlySkills).toContain('git')
    expect(evaluated.gapSkills).not.toContain('sql')
  })
})

describe('RoleCardsComparison', () => {
  it('renders loading and empty selection states, then allows adding and removing up to 3 role cards', async () => {
    const loadProfiles = vi.fn().mockResolvedValue(sampleProfiles)
    const loadSnapshot = vi.fn().mockResolvedValue({
      confirmedEvidenceSkills: ['sql', 'git'],
      evidenceLabelsBySkill: { sql: ['Proyecto Backend: SQL'] },
      declaredSkills: ['html', 'css'],
    } as CandidateEvidenceSnapshot)

    render(
      <RoleCardsComparison
        accessToken="token-test"
        loadProfiles={loadProfiles}
        loadSnapshot={loadSnapshot}
      />,
    )

    expect(screen.getByText(/Cargando perfiles de rol/i)).toBeDefined()
    await screen.findByText(/Selecciona entre 1 y 3 perfiles de rol/i)

    fireEvent.click(screen.getByRole('button', { name: /A.*adir: Backend Developer Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /A.*adir: Frontend Developer Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /A.*adir: QA Automation Junior/i }))

    expect(screen.getByTestId('role-card-backend')).toBeDefined()
    expect(screen.getByTestId('role-card-frontend')).toBeDefined()
    expect(screen.getByTestId('role-card-qa_automation')).toBeDefined()

    fireEvent.click(screen.getByRole('button', { name: /Quitar: Backend Developer Junior/i }))
    await waitFor(() => {
      expect(screen.queryByTestId('role-card-backend')).toBeNull()
    })
  })

  it('enforces the maximum of 3 role cards and shows status feedback', async () => {
    const fourProfiles: RoleProfileDefinition[] = [
      sampleProfiles[0],
      sampleProfiles[1],
      sampleProfiles[2],
      { ...sampleProfiles[0], role_id: 'extra' as unknown as RoleProfileDefinition['role_id'], name: 'Backend Extra Profile' },
    ]

    render(
      <RoleCardsComparison
        accessToken="token-test"
        loadProfiles={vi.fn().mockResolvedValue(fourProfiles)}
        loadSnapshot={vi.fn().mockResolvedValue({
          confirmedEvidenceSkills: [],
          evidenceLabelsBySkill: {},
          declaredSkills: [],
        } as CandidateEvidenceSnapshot)}
      />,
    )

    await screen.findByText(/Selecciona entre 1 y 3 perfiles de rol/i)
    fireEvent.click(screen.getByRole('button', { name: /A.*adir: Backend Developer Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /A.*adir: Frontend Developer Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /A.*adir: QA Automation Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /A.*adir: Backend Extra Profile/i }))

    expect(screen.queryByText('Backend Extra Profile', { selector: 'h3' })).toBeNull()
    expect(screen.getByText(/Solo puedes comparar hasta 3 role cards a la vez/i)).toBeDefined()
  })

  it('renders error and empty states', async () => {
    render(
      <RoleCardsComparison
        accessToken="token-test"
        loadProfiles={vi.fn().mockRejectedValue(new Error('Fallo al cargar perfiles'))}
        loadSnapshot={vi.fn().mockResolvedValue({
          confirmedEvidenceSkills: [],
          evidenceLabelsBySkill: {},
          declaredSkills: [],
        } as CandidateEvidenceSnapshot)}
      />,
    )

    expect(await screen.findByRole('alert')).toBeDefined()
    expect(screen.getByText(/Fallo al cargar perfiles/i)).toBeDefined()

    cleanup()
    render(
      <RoleCardsComparison
        accessToken="token-test"
        loadProfiles={vi.fn().mockResolvedValue([])}
        loadSnapshot={vi.fn().mockResolvedValue({
          confirmedEvidenceSkills: [],
          evidenceLabelsBySkill: {},
          declaredSkills: [],
        } as CandidateEvidenceSnapshot)}
      />,
    )

    expect(await screen.findByText(/No hay perfiles de rol disponibles para comparar/i)).toBeDefined()
  })

  it('shows evidence presentation distinguishing confirmed, declared-only and gaps', async () => {
    render(
      <RoleCardsComparison
        accessToken="token-test"
        loadProfiles={vi.fn().mockResolvedValue([ROLE_PROFILES_V1[0]])}
        loadSnapshot={vi.fn().mockResolvedValue({
          confirmedEvidenceSkills: ['sql'],
          evidenceLabelsBySkill: { sql: ['Proyecto API: SQL'] },
          declaredSkills: ['sql', 'git'],
        } as CandidateEvidenceSnapshot)}
      />,
    )

    await screen.findByText(/Selecciona entre 1 y 3 perfiles de rol/i)
    fireEvent.click(screen.getByRole('button', { name: /A.*adir: Backend Developer Junior/i }))

    expect(await screen.findByTestId('role-card-backend')).toBeDefined()
    expect(screen.getAllByText(/Evidencia confirmada/i).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/Solo declaradas/i).length).toBeGreaterThan(0)
    expect(screen.getAllByText(/Brechas esenciales pendientes/i).length).toBeGreaterThan(0)
  })

  it('renders in EN after language change and updates without reload', async () => {
    render(
      <RoleCardsComparison
        accessToken="token-test"
        loadProfiles={vi.fn().mockResolvedValue([ROLE_PROFILES_V1[0]])}
        loadSnapshot={vi.fn().mockResolvedValue({
          confirmedEvidenceSkills: ['sql'],
          evidenceLabelsBySkill: { sql: ['Proyecto API: SQL'] },
          declaredSkills: ['sql', 'git'],
        } as CandidateEvidenceSnapshot)}
      />,
    )

    await screen.findByText(/Selecciona entre 1 y 3 perfiles de rol/i)
    await i18n.changeLanguage('en')

    expect(await screen.findByRole('heading', { name: 'Role card comparison (up to 3)' })).toBeDefined()
    expect(await screen.findByText(/Select between 1 and 3 role profiles/i)).toBeDefined()
    expect(screen.getByRole('button', { name: /Add: Backend Developer Junior/i })).toBeDefined()
    expect(screen.queryByText(/Selecciona entre 1 y 3 perfiles de rol/i)).toBeNull()
  })

})
