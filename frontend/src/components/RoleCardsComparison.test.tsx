import { renderToString } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { evaluateRoleProfileCard, ROLE_PROFILES_V1 } from '../api/candidateMatching'
import type { CandidateEvidenceSnapshot } from '../types/matching'
import { RoleCardsComparison } from './RoleCardsComparison'

describe('RoleCardsComparison', () => {
  it('distinguishes confirmed evidence, declared-only skills and gaps in evaluation', () => {
    const snapshot: CandidateEvidenceSnapshot = {
      confirmedEvidenceSkills: ['sql'],
      evidenceLabelsBySkill: { sql: ['API Pedidos: SQL (PostgreSQL)'] },
      declaredSkills: ['sql', 'git', 'openapi'],
    }

    const evaluated = evaluateRoleProfileCard(ROLE_PROFILES_V1[0], snapshot)

    expect(evaluated.essentialConfirmedCount).toBe(1)
    expect(evaluated.essentialDeclaredOnlyCount).toBe(1)
    expect(evaluated.confirmedSkills).toEqual(['sql'])
    expect(evaluated.declaredOnlySkills).toEqual(['git', 'openapi'])
    expect(evaluated.gapSkills).toEqual([])
  })

  it('exposes essential gaps and actionable next steps when evidence is missing', () => {
    const snapshot: CandidateEvidenceSnapshot = {
      confirmedEvidenceSkills: [],
      evidenceLabelsBySkill: {},
      declaredSkills: ['html'],
    }

    const evaluated = evaluateRoleProfileCard(ROLE_PROFILES_V1[1], snapshot)

    expect(evaluated.essentialConfirmedCount).toBe(0)
    expect(evaluated.essentialDeclaredOnlyCount).toBe(1)
    expect(evaluated.declaredOnlySkills).toEqual(['html'])
    expect(evaluated.gapSkills).toEqual(['css', 'git'])
    expect(evaluated.actionableSteps.length).toBeLessThanOrEqual(3)
    expect(evaluated.actionableSteps.length).toBeGreaterThan(0)
  })

  it('renders loading and comparison heading cleanly via SSR', () => {
    const html = renderToString(<RoleCardsComparison accessToken="token-test" />)

    expect(html).toContain('Comparación de role cards (hasta 3)')
    expect(html).toContain('Cargando perfiles de rol y evidencias')
  })
})
