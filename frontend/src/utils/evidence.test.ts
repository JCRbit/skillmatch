import { describe, expect, it } from 'vitest'
import type { Evidence } from '../types/projects'
import {
  availableActions,
  buildCorrectionPayload,
  countPending,
  evidenceSourceLabel,
  replaceEvidence,
  safeHttpUrl,
  splitEvidences,
} from './evidence'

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

describe('availableActions', () => {
  it('ofrece confirmar, corregir y retirar mientras está pendiente', () => {
    expect(availableActions('proposed')).toEqual(['confirm', 'correct', 'withdraw'])
  })

  it('permite corregir o retirar una señal ya revisada', () => {
    expect(availableActions('confirmed')).toEqual(['correct', 'withdraw'])
    expect(availableActions('corrected')).toEqual(['correct', 'withdraw'])
  })

  it('una señal retirada solo se puede restaurar', () => {
    expect(availableActions('withdrawn')).toEqual(['confirm'])
  })
})

describe('buildCorrectionPayload', () => {
  const base = { canonicalId: 'java', matchedTerm: 'Java', note: '' }

  it('envía solo la competencia cuando es lo único que cambia', () => {
    const result = buildCorrectionPayload(evidence(), { ...base, canonicalId: 'javascript' })

    expect(result).toEqual({
      ok: true,
      payload: { action: 'correct', canonical_id: 'javascript' },
    })
  })

  it('normaliza espacios del término y envía la nota recortada', () => {
    const result = buildCorrectionPayload(evidence(), {
      ...base,
      matchedTerm: '  Java   SE ',
      note: '  Usé Java SE 17  ',
    })

    expect(result).toEqual({
      ok: true,
      payload: { action: 'correct', matched_term: 'Java SE', note: 'Usé Java SE 17' },
    })
  })

  it('no reenvía una nota que no ha cambiado', () => {
    const result = buildCorrectionPayload(evidence({ note: 'igual' }), {
      ...base,
      canonicalId: 'javascript',
      note: 'igual',
    })

    expect(result).toEqual({ ok: true, payload: { action: 'correct', canonical_id: 'javascript' } })
  })

  it('rechaza una corrección sin cambios (el backend exige al menos un campo)', () => {
    const result = buildCorrectionPayload(evidence(), base)

    expect(result.ok).toBe(false)
  })

  it('envía null cuando se elimina una nota existente', () => {
    const result = buildCorrectionPayload(evidence({ note: 'Nota anterior' }), {
      ...base,
      note: '',
    })

    expect(result).toEqual({
      ok: true,
      payload: { action: 'correct', note: null },
    })
  })

  it('no envía null si la nota ya estaba vacía', () => {
    const result = buildCorrectionPayload(evidence({ note: null }), {
      ...base,
      canonicalId: 'javascript',
      note: '',
    })

    expect(result).toEqual({
      ok: true,
      payload: { action: 'correct', canonical_id: 'javascript' },
    })
  })

  it.each([
    ['sin competencia', { ...base, canonicalId: '' }],
    ['término vacío', { ...base, matchedTerm: '   ' }],
    ['término demasiado largo', { ...base, matchedTerm: 'x'.repeat(121) }],
    ['nota demasiado larga', { ...base, note: 'x'.repeat(501) }],
  ])('rechaza %s', (_name, values) => {
    expect(buildCorrectionPayload(evidence(), values).ok).toBe(false)
  })
})

describe('listas de evidencias', () => {
  const list = [
    evidence({ id: 1, status: 'proposed' }),
    evidence({ id: 2, status: 'withdrawn' }),
    evidence({ id: 3, status: 'confirmed' }),
  ]

  it('separa activas y retiradas', () => {
    const { active, withdrawn } = splitEvidences(list)

    expect(active.map((e) => e.id)).toEqual([1, 3])
    expect(withdrawn.map((e) => e.id)).toEqual([2])
  })

  it('cuenta las pendientes de revisar', () => {
    expect(countPending(list)).toBe(1)
  })

  it('sustituye por id sin alterar el orden ni mutar la lista original', () => {
    const updated = evidence({ id: 3, status: 'withdrawn' })

    const next = replaceEvidence(list, updated)

    expect(next.map((e) => e.status)).toEqual(['proposed', 'withdrawn', 'withdrawn'])
    expect(list[2].status).toBe('confirmed')
  })
})

describe('evidenceSourceLabel', () => {
  it('traduce los campos conocidos y no muestra valores desconocidos', () => {
    expect(evidenceSourceLabel('stack')).toBe('el stack')
    expect(evidenceSourceLabel('<script>')).toBe('otro campo')
  })
})

describe('safeHttpUrl', () => {
  it('acepta http y https', () => {
    expect(safeHttpUrl('https://github.com/ejemplo/repo')).toBe('https://github.com/ejemplo/repo')
    expect(safeHttpUrl(' http://ejemplo.es ')).toBe('http://ejemplo.es')
  })

  it.each(['javascript:alert(1)', 'data:text/html,<b>x</b>', 'ftp://x.es', 'no es url', '', null])(
    'rechaza %s',
    (value) => {
      expect(safeHttpUrl(value)).toBeNull()
    },
  )
})
