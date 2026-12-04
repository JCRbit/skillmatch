/**
 * Contrato del frontend con los endpoints de proyectos y evidencias del backend
 * (`/api/v1/candidates/me/projects…`, tareas S-06 y S-07).
 *
 * Los valores constantes se exportan para poder comprobarlos contra `backend/openapi.json`
 * (`src/api/projectsContract.test.ts`): si el backend cambia el contrato, esa prueba falla.
 */

export const PROJECT_SOURCE_TYPES = ['manual', 'github', 'portfolio', 'other'] as const
export type ProjectSourceType = (typeof PROJECT_SOURCE_TYPES)[number]

export const EVIDENCE_STATUSES = ['proposed', 'confirmed', 'corrected', 'withdrawn'] as const
export type EvidenceStatus = (typeof EVIDENCE_STATUSES)[number]

export const EVIDENCE_ACTIONS = ['confirm', 'correct', 'withdraw'] as const
export type EvidenceReviewAction = (typeof EVIDENCE_ACTIONS)[number]

/** Límites de validación del backend (`CandidateProjectCreate`, `EvidenceReviewRequest`). */
export const PROJECT_LIMITS = {
  name: 120,
  role: 120,
  description: 5000,
  sourceUrl: 500,
  stackItems: 30,
  stackItemLength: 60,
} as const

export const EVIDENCE_LIMITS = {
  matchedTerm: 120,
  note: 500,
} as const

export interface Project {
  id: number
  name: string
  description: string
  role: string
  stack: string[]
  source_type: ProjectSourceType
  source_url: string | null
  /** Fecha ISO `YYYY-MM-DD`. */
  project_date: string
  created_at: string
  updated_at: string
}

/** Señal de competencia detectada en un proyecto y sujeta a revisión del candidato. */
export interface Evidence {
  id: number
  canonical_id: string
  skill_label: string
  matched_term: string
  /** Campo del proyecto donde se encontró el término: `name`, `description`, `role` o `stack`. */
  source: string
  status: EvidenceStatus
  note: string | null
  created_at: string
  updated_at: string
}

export interface ProjectWithEvidences extends Project {
  evidences: Evidence[]
}

export interface ProjectCreatePayload {
  name: string
  description: string
  role: string
  stack: string[]
  source_type: ProjectSourceType
  source_url: string | null
  project_date: string
}

export interface GitHubRepositoryPreview {
  repository_url: string
  available: boolean
  suggested: boolean
  name: string | null
  description: string | null
  primary_language: string | null
  languages: string[]
  topics: string[]
  created_at: string | null
  pushed_at: string | null
  updated_at: string | null
  readme: string | null
  error_kind: string | null
  manual_entry_message: string | null
  manual_entry_available: boolean
}

export interface EvidenceReviewPayload {
  action: EvidenceReviewAction
  /** Solo con `correct`: identificador de una skill de la taxonomía. */
  canonical_id?: string
  /** Solo con `correct`. */
  matched_term?: string
  /** `null` borra la nota existente; omitir el campo la conserva. */
  note?: string | null
}


/**
 * Snapshot de una evidencia incluido en el historial.
 * Todos los campos son opcionales para admitir snapshots históricos parciales.
 * El texto de las notas nunca se expone: solo se indica si existía.
 */
export interface EvidenceAuditSnapshot {
  canonical_id?: string
  skill_label?: string
  matched_term?: string
  source?: string
  status?: EvidenceStatus
  note_present?: boolean
}

/** Entrada del historial de auditoría de una evidencia. */
export interface EvidenceAuditEntry {
  action: EvidenceReviewAction
  from_status: EvidenceStatus
  to_status: EvidenceStatus
  before: EvidenceAuditSnapshot
  after: EvidenceAuditSnapshot
  created_at: string
}
