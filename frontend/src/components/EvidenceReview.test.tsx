import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'
import type { Evidence } from '../types/projects'
import { EvidenceCard } from './EvidenceCard'
import { EvidenceCorrectionForm } from './EvidenceCorrectionForm'
import { EvidenceReviewList } from './EvidenceReviewList'
import { ProjectForm } from './ProjectForm'

function evidence(overrides: Partial<Evidence> = {}): Evidence {
  return {
    id: 1,
    canonical_id: 'java',
    skill_label: 'Programación con Java',
    matched_term: 'Java',
    source: 'stack',
    status: 'proposed',
    note: null,
    created_at: '2026-11-20T10:00:00Z',
    updated_at: '2026-11-20T10:00:00Z',
    ...overrides,
  }
}

const noop = vi.fn(async () => true)

function renderCard(e: Evidence, busy = false): string {
  return renderToStaticMarkup(<EvidenceCard evidence={e} busy={busy} onReview={noop} />)
}

describe('EvidenceCard', () => {
  it('una señal pendiente ofrece confirmar, corregir y retirar', () => {
    const html = renderCard(evidence())

    expect(html).toContain('Programación con Java')
    expect(html).toContain('Pendiente de revisar')
    expect(html).toContain('Detectada en el stack a partir de «Java»')
    expect(html).toContain('aria-label="Confirmar Programación con Java"')
    expect(html).toContain('aria-label="Corregir Programación con Java"')
    expect(html).toContain('aria-label="Retirar Programación con Java"')
  })

  it('una señal confirmada ya no ofrece confirmar', () => {
    const html = renderCard(evidence({ status: 'confirmed' }))

    expect(html).toContain('Confirmada')
    expect(html).not.toContain('aria-label="Confirmar')
    expect(html).toContain('aria-label="Corregir')
  })

  it('una señal retirada solo ofrece restaurar', () => {
    const html = renderCard(evidence({ status: 'withdrawn' }))

    expect(html).toContain('aria-label="Restaurar Programación con Java"')
    expect(html).not.toContain('aria-label="Corregir')
    expect(html).not.toContain('aria-label="Retirar')
  })

  it('bloquea las acciones mientras hay una petición en curso', () => {
    const html = renderCard(evidence(), true)

    expect(html.match(/disabled=""/g)).toHaveLength(3)
  })

  it('muestra la nota del candidato escapada', () => {
    const html = renderCard(evidence({ note: '<img src=x onerror=alert(1)>' }))

    expect(html).toContain('Tu nota: &lt;img src=x onerror=alert(1)&gt;')
    expect(html).not.toContain('<img')
  })
})

describe('EvidenceCorrectionForm', () => {
  it('permite elegir cualquier skill de la taxonomía, agrupada por categoría', () => {
    const html = renderToStaticMarkup(
      <EvidenceCorrectionForm evidence={evidence()} busy={false} onSubmit={noop} onCancel={vi.fn()} />,
    )

    expect(html).toContain('Competencia correcta')
    expect(html).toContain('<optgroup label="Lenguajes de programación">')
    expect(html).toContain('value="javascript"')
    expect(html).toContain('Guardar corrección')
  })

  it('conserva como opción una skill que no esté en la copia de la taxonomía', () => {
    const html = renderToStaticMarkup(
      <EvidenceCorrectionForm
        evidence={evidence({ canonical_id: 'nueva-skill', skill_label: 'Skill nueva' })}
        busy={false}
        onSubmit={noop}
        onCancel={vi.fn()}
      />,
    )

    expect(html).toContain('value="nueva-skill"')
    expect(html).toContain('Skill nueva')
  })
})

describe('EvidenceReviewList', () => {
  it('cuenta pendientes y agrupa las retiradas aparte', () => {
    const html = renderToStaticMarkup(
      <EvidenceReviewList
        evidences={[
          evidence({ id: 1 }),
          evidence({ id: 2, status: 'withdrawn', skill_label: 'Retirada X' }),
        ]}
        pendingIds={new Set()}
        onReview={noop}
      />,
    )

    expect(html).toContain('1 señal pendiente de revisar')
    expect(html).toContain('Retiradas (1)')
    expect(html).toContain('Retirada X')
  })

  it('explica qué hacer si no se detectó ninguna competencia', () => {
    const html = renderToStaticMarkup(
      <EvidenceReviewList evidences={[]} pendingIds={new Set()} onReview={noop} />,
    )

    expect(html).toContain('No hemos detectado competencias')
  })

  it('bloquea simultáneamente las acciones de todas las evidencias pendientes', () => {
    const html = renderToStaticMarkup(
      <EvidenceReviewList
        evidences={[
          evidence({ id: 1 }),
          evidence({ id: 2, canonical_id: 'python', skill_label: 'Python' }),
        ]}
        pendingIds={new Set([1, 2])}
        onReview={noop}
      />,
    )

    // Cada evidencia propuesta tiene tres acciones.
    expect(html.match(/disabled=""/g)).toHaveLength(6)
  })
})

describe('ProjectForm', () => {
  it('pide fuente y fecha, y avisa de que no se ejecuta código', () => {
    const html = renderToStaticMarkup(<ProjectForm onSubmit={vi.fn()} />)

    expect(html).toContain('Nombre del proyecto *')
    expect(html).toContain('Enlace de la fuente')
    expect(html).toContain('Fecha del proyecto *')
    expect(html).toContain('Repositorio de GitHub')
    expect(html).toContain('no descarga ni ejecuta tu código')
  })
})
