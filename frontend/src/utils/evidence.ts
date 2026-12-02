import type {
  Evidence,
  EvidenceReviewAction,
  EvidenceReviewPayload,
  EvidenceStatus,
} from '../types/projects'
import { EVIDENCE_LIMITS } from '../types/projects'

export const EVIDENCE_STATUS_LABELS: Record<EvidenceStatus, string> = {
  proposed: 'Pendiente de revisar',
  confirmed: 'Confirmada',
  corrected: 'Corregida',
  withdrawn: 'Retirada',
}

const SOURCE_LABELS: Record<string, string> = {
  name: 'el nombre del proyecto',
  description: 'la descripción',
  role: 'el rol',
  stack: 'el stack',
}

export function evidenceSourceLabel(source: string): string {
  return SOURCE_LABELS[source] ?? 'otro campo'
}

/** Acciones que se ofrecen según el estado actual de la señal. */
export function availableActions(status: EvidenceStatus): EvidenceReviewAction[] {
  switch (status) {
    case 'proposed':
      return ['confirm', 'correct', 'withdraw']
    case 'confirmed':
    case 'corrected':
      return ['correct', 'withdraw']
    case 'withdrawn':
      // Retirar es reversible: volver a confirmar la restaura.
      return ['confirm']
  }
}

export const CONFIRM_PAYLOAD: EvidenceReviewPayload = Object.freeze({ action: 'confirm' })
export const WITHDRAW_PAYLOAD: EvidenceReviewPayload = Object.freeze({ action: 'withdraw' })

export function splitEvidences(evidences: readonly Evidence[]): {
  active: Evidence[]
  withdrawn: Evidence[]
} {
  return {
    active: evidences.filter((e) => e.status !== 'withdrawn'),
    withdrawn: evidences.filter((e) => e.status === 'withdrawn'),
  }
}

export function countPending(evidences: readonly Evidence[]): number {
  return evidences.filter((e) => e.status === 'proposed').length
}

/** Sustituye la señal con el mismo `id` por la devuelta por el servidor, conservando el orden. */
export function replaceEvidence(evidences: readonly Evidence[], updated: Evidence): Evidence[] {
  return evidences.map((e) => (e.id === updated.id ? updated : e))
}

export interface CorrectionValues {
  canonicalId: string
  matchedTerm: string
  note: string
}

export type CorrectionResult =
  | { ok: true; payload: EvidenceReviewPayload }
  | { ok: false; error: string }

function collapseSpaces(value: string): string {
  return value.split(/\s+/).filter(Boolean).join(' ')
}

/**
 * Construye el cuerpo de una corrección enviando solo lo que cambia.
 *
 * El backend exige al menos un campo de corrección y fija la etiqueta de la skill a partir de la
 * taxonomía cuando se cambia `canonical_id`, por eso nunca se envía `skill_label`.
 */
export function buildCorrectionPayload(
  evidence: Evidence,
  values: CorrectionValues,
): CorrectionResult {
  const term = collapseSpaces(values.matchedTerm)
  const note = values.note.trim()

  if (!values.canonicalId) {
    return { ok: false, error: 'Elige una competencia.' }
  }
  if (term.length === 0) {
    return { ok: false, error: 'El término detectado no puede quedar vacío.' }
  }
  if (term.length > EVIDENCE_LIMITS.matchedTerm) {
    return {
      ok: false,
      error: `El término detectado admite hasta ${EVIDENCE_LIMITS.matchedTerm} caracteres.`,
    }
  }
  if (note.length > EVIDENCE_LIMITS.note) {
    return { ok: false, error: `La nota admite hasta ${EVIDENCE_LIMITS.note} caracteres.` }
  }

  const payload: EvidenceReviewPayload = { action: 'correct' }
  if (values.canonicalId !== evidence.canonical_id) payload.canonical_id = values.canonicalId
  if (term !== evidence.matched_term) payload.matched_term = term

  const normalizedNote = note.length > 0 ? note : null
  if (normalizedNote !== evidence.note) payload.note = normalizedNote

  if (
    payload.canonical_id === undefined &&
    payload.matched_term === undefined &&
    payload.note === undefined
  ) {
    return {
      ok: false,
      error: 'No hay cambios: elige otra competencia, edita el término o añade o borra la nota.',
    }
  }
  return { ok: true, payload }
}

/**
 * Devuelve la URL solo si es http(s). Los datos del proyecto no son de fiar: un enlace
 * `javascript:` o `data:` no debe llegar nunca a un atributo `href`.
 */
export function safeHttpUrl(value: string | null | undefined): string | null {
  if (!value) return null
  const trimmed = value.trim()
  try {
    const url = new URL(trimmed)
    return url.protocol === 'http:' || url.protocol === 'https:' ? trimmed : null
  } catch {
    return null
  }
}
