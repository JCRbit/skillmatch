// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import type { MatchFitCardRead, MatchRunRead } from '../api/matching'
import i18n from '../i18n'
import { RequirementFitCard } from './RequirementFitCard'

const fitCard: MatchFitCardRead = {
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
      explanation: 'La competencia está respaldada por un proyecto.',
      evidences: [
        {
          source: 'confirmed_evidence',
          label: 'Proyecto API REST',
          detail: 'Implementación de endpoints con FastAPI.',
          observed_at: '2026-11-20T10:00:00Z',
        },
      ],
    },
    {
      kind: 'essential_skill',
      requirement: 'PostgreSQL',
      state: 'pending',
      source: 'none',
      rule_version: 'M-01-v1',
      explanation: 'Todavía no hay evidencia suficiente.',
      evidences: [],
    },
  ],
  desirable_results: [
    {
      kind: 'desirable_skill',
      requirement: 'Docker',
      state: 'partial',
      source: 'declared_skill',
      rule_version: 'M-01-v1',
      explanation: 'La competencia está declarada, pero falta evidencia adicional.',
      evidences: [],
    },
  ],
  objective_results: [
    {
      kind: 'objective_condition',
      requirement: 'Modalidad remota',
      state: 'not_covered',
      source: 'profile',
      rule_version: 'M-01-v1',
      explanation: 'No consta que se cumpla esta condición.',
      evidences: [],
    },
  ],
  evidence_coverage: {
    numerator: 2,
    denominator: 3,
    ratio: 2 / 3,
  },
}

const matchRun: MatchRunRead = {
  run_id: 501,
  candidate_id: 12,
  vacancy_id: 101,
  rule_version: 'M-01-v1',
  run_at: '2026-12-01T10:00:00Z',
  is_stale: false,
  fit_card: fitCard,
}

afterEach(async () => {
  cleanup()
  await i18n.changeLanguage('es')
})

describe('RequirementFitCard', () => {
  it('renders the three requirement categories and their states', () => {
    render(<RequirementFitCard fitCard={fitCard} matchRun={matchRun} />)

    expect(screen.getByText('Requisitos esenciales')).toBeDefined()
    expect(screen.getByText('Requisitos deseables')).toBeDefined()
    expect(screen.getByText('Condiciones objetivas')).toBeDefined()

    expect(screen.getByText('Cubierto')).toBeDefined()
    expect(screen.getByText('Parcialmente cubierto')).toBeDefined()
    expect(screen.getByText('Pendiente de evidencia')).toBeDefined()
    expect(screen.getByText('Sin cobertura')).toBeDefined()
    expect(screen.getAllByRole('status')).toHaveLength(4)
  })

  it('renders evidence labels, sources and details', () => {
    render(<RequirementFitCard fitCard={fitCard} matchRun={matchRun} />)

    expect(screen.getByText('Proyecto API REST')).toBeDefined()
    expect(screen.getAllByText('Evidencia confirmada')).toHaveLength(2)
    expect(screen.getByText('Implementación de endpoints con FastAPI.')).toBeDefined()
  })

  it('explains evidence coverage without presenting it as suitability', () => {
    render(<RequirementFitCard fitCard={fitCard} matchRun={matchRun} />)

    expect(screen.getByText(/2 de 3/)).toBeDefined()
    expect(screen.getByText(/no idoneidad ni probabilidad de contratación/i)).toBeDefined()
  })

  it('shows a warning when the persisted match run is stale', () => {
    render(
      <RequirementFitCard
        fitCard={fitCard}
        matchRun={{ ...matchRun, is_stale: true }}
      />,
    )

    expect(
        screen.getByText(/Esta ficha está desactualizada/i),
    ).toBeDefined()
  })

  it('explains when there are no skill requirements to evaluate', () => {
    const emptyCoverageCard: MatchFitCardRead = {
      ...fitCard,
      essential_results: [],
      desirable_results: [],
      evidence_coverage: {
        numerator: 0,
        denominator: 0,
        ratio: null,
      },
    }

    render(
      <RequirementFitCard
        fitCard={emptyCoverageCard}
        matchRun={{
          ...matchRun,
          fit_card: emptyCoverageCard,
        }}
      />,
    )

    expect(
      screen.getByText(/no hay requisitos de competencias que evaluar/i),
    ).toBeDefined()
  })

  it('shows the rule version and persisted run identifier', () => {
    render(<RequirementFitCard fitCard={fitCard} matchRun={matchRun} />)

    expect(screen.getByText('Reglas: M-01-v1')).toBeDefined()
    expect(screen.getByText('Identificador: 501')).toBeDefined()
  })

  it('renders key labels in English when language is en', async () => {
    await i18n.changeLanguage('en')
    render(<RequirementFitCard fitCard={fitCard} matchRun={matchRun} />)

    expect(screen.getByText('Essential requirements')).toBeDefined()
    expect(screen.getByText('Desirable requirements')).toBeDefined()
    expect(screen.getByText('Objective conditions')).toBeDefined()
    expect(screen.getByText('Covered')).toBeDefined()
    expect(screen.getByText('Partially covered')).toBeDefined()
    expect(screen.getByText('Evidence pending')).toBeDefined()
    expect(screen.getByText('Not covered')).toBeDefined()
    expect(screen.getByText(/This measures evidence availability, not suitability or hiring probability/i)).toBeDefined()
  })
})
