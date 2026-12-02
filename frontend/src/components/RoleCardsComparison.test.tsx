// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { evaluateRoleProfileCard, ROLE_PROFILES_V1 } from '../api/candidateMatching'
import type { CandidateEvidenceSnapshot, RoleProfileDefinition } from '../types/matching'
import { RoleCardsComparison } from './RoleCardsComparison'

const sampleProfiles: RoleProfileDefinition[] = [
  ROLE_PROFILES_V1[0],
  ROLE_PROFILES_V1[1],
  ROLE_PROFILES_V1[2],
]

describe('RoleCardsComparison', () => {
  afterEach(() => {
    cleanup()
  })

  it('distinguishes confirmed evidence, declared-only skills and gaps in evaluation', () => {
    const snapshot: CandidateEvidenceSnapshot = {
      confirmedEvidenceSkills: ['sql'],
      evidenceLabelsBySkill: { sql: ['API Pedidos: SQL (PostgreSQL)'] },
      declaredSkills: ['sql', 'git', 'fastapi'],
    }

    const evaluated = evaluateRoleProfileCard(ROLE_PROFILES_V1[0], snapshot)

    expect(evaluated.essentialConfirmedCount).toBe(1)
    expect(evaluated.essentialDeclaredOnlyCount).toBe(1)
    expect(evaluated.confirmedSkills).toEqual(['sql'])
    expect(evaluated.declaredOnlySkills).toEqual(['git', 'fastapi'])
    expect(evaluated.gapSkills).toEqual([])
  })

  it('renders loading and empty selection states, then allows adding and removing up to 3 role cards', async () => {
    const loadProfiles = vi.fn().mockResolvedValue(sampleProfiles)
    const loadSnapshot = vi.fn().mockResolvedValue({
      confirmedEvidenceSkills: ['sql', 'git'],
      evidenceLabelsBySkill: { sql: ['Proyecto Backend: SQL'] },
      declaredSkills: ['html', 'css'],
    })

    render(
      <RoleCardsComparison
        accessToken="token-test"
        loadProfiles={loadProfiles}
        loadSnapshot={loadSnapshot}
      />,
    )

    expect(screen.getByText(/Cargando perfiles de rol/i)).toBeDefined()

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Añadir: Backend Developer Junior/i })).toBeDefined()
    })

    fireEvent.click(screen.getByRole('button', { name: /Añadir: Backend Developer Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /Añadir: Frontend Developer Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /Añadir: QA Automation Junior/i }))

    expect(screen.getByTestId('role-card-backend')).toBeDefined()
    expect(screen.getByTestId('role-card-frontend')).toBeDefined()
    expect(screen.getByTestId('role-card-qa_automation')).toBeDefined()

    fireEvent.click(screen.getByRole('button', { name: /Quitar: Backend Developer Junior/i }))
    expect(screen.queryByTestId('role-card-backend')).toBeNull()
  })

  it('enforces the maximum of 3 role cards when attempting to add a 4th profile', async () => {
    const fourthProfile: RoleProfileDefinition = {
      ...ROLE_PROFILES_V1[0],
      role_id: 'backend',
      name: 'Backend Developer Junior',
    }
    const profilesWithExtra: RoleProfileDefinition[] = [
      { ...ROLE_PROFILES_V1[0], essential_skills: ['sql', 'git'] },
      { ...ROLE_PROFILES_V1[1], essential_skills: ['html', 'css', 'git'] },
      { ...ROLE_PROFILES_V1[2], essential_skills: ['test_design', 'api_testing', 'git'] },
      { ...fourthProfile, name: 'Backend Extra Profile' },
    ]

    render(
      <RoleCardsComparison
        accessToken="token-test"
        loadProfiles={vi.fn().mockResolvedValue(profilesWithExtra)}
        loadSnapshot={vi.fn().mockResolvedValue({
          confirmedEvidenceSkills: [],
          evidenceLabelsBySkill: {},
          declaredSkills: [],
        })}
      />,
    )

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Añadir: Backend Developer Junior/i })).toBeDefined()
    })

    fireEvent.click(screen.getByRole('button', { name: /Añadir: Backend Developer Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /Añadir: Frontend Developer Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /Añadir: QA Automation Junior/i }))
    fireEvent.click(screen.getByRole('button', { name: /Añadir: Backend Extra Profile/i }))

    expect(screen.queryByText(/Backend Extra Profile/i)).toBeNull()
    expect(screen.getByText(/Solo puedes comparar hasta 3 role cards a la vez/i)).toBeDefined()
  })

  it('renders error alert when loading profiles fails', async () => {
    render(
      <RoleCardsComparison
        accessToken="token-test"
        loadProfiles={vi.fn().mockRejectedValue(new Error('Fallo al cargar perfiles'))}
        loadSnapshot={vi.fn().mockResolvedValue({
          confirmedEvidenceSkills: [],
          evidenceLabelsBySkill: {},
          declaredSkills: [],
        })}
      />,
    )

    expect(await screen.findByRole('alert')).toBeDefined()
    expect(screen.getByText(/Fallo al cargar perfiles/i)).toBeDefined()
  })
})
