import type { Project, ProjectCreatePayload, ProjectSourceType } from '../types/projects'
import { PROJECT_LIMITS, PROJECT_SOURCE_TYPES } from '../types/projects'
import { safeHttpUrl } from './evidence'

export interface ProjectFormValues {
  name: string
  role: string
  description: string
  /** Tecnologías separadas por comas, punto y coma o saltos de línea. */
  stack: string
  sourceType: ProjectSourceType
  sourceUrl: string
  projectDate: string
}

export type ProjectFormField = keyof ProjectFormValues
export type ProjectFormErrors = Partial<Record<ProjectFormField, string>>

export type ProjectFormResult =
  | { ok: true; payload: ProjectCreatePayload }
  | { ok: false; errors: ProjectFormErrors }

export const SOURCE_TYPE_LABELS: Record<ProjectSourceType, string> = {
  manual: 'Entrada manual',
  github: 'Repositorio de GitHub',
  portfolio: 'Portfolio o web personal',
  other: 'Otra fuente',
}

/** Fecha local `YYYY-MM-DD` (no la UTC, que puede ser el día anterior o siguiente). */
export function todayIso(now: Date = new Date()): string {
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

export function emptyProjectForm(today: string): ProjectFormValues {
  return {
    name: '',
    role: '',
    description: '',
    stack: '',
    sourceType: 'manual',
    sourceUrl: '',
    projectDate: today,
  }
}

function collapseSpaces(value: string): string {
  return value.split(/\s+/).filter(Boolean).join(' ')
}

/** Separa el stack, normaliza espacios y elimina repetidos (sin distinguir mayúsculas). */
export function parseStack(text: string): string[] {
  const seen = new Set<string>()
  const items: string[] = []
  for (const part of text.split(/[,;\n]/)) {
    const item = collapseSpaces(part)
    const key = item.toLowerCase()
    if (item && !seen.has(key)) {
      seen.add(key)
      items.push(item)
    }
  }
  return items
}

function isRealDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false
  const parsed = new Date(`${value}T00:00:00Z`)
  return !Number.isNaN(parsed.getTime()) && parsed.toISOString().startsWith(value)
}

export function validateProjectForm(values: ProjectFormValues): ProjectFormResult {
  const errors: ProjectFormErrors = {}

  const name = collapseSpaces(values.name)
  const role = collapseSpaces(values.role)
  const description = values.description.trim()
  const stack = parseStack(values.stack)
  const sourceUrl = values.sourceUrl.trim()

  if (!name) errors.name = 'Indica el nombre del proyecto.'
  else if (name.length > PROJECT_LIMITS.name) {
    errors.name = `El nombre admite hasta ${PROJECT_LIMITS.name} caracteres.`
  }

  if (!role) errors.role = 'Indica cuál fue tu rol en el proyecto.'
  else if (role.length > PROJECT_LIMITS.role) {
    errors.role = `El rol admite hasta ${PROJECT_LIMITS.role} caracteres.`
  }

  if (!description) errors.description = 'Describe qué hiciste en el proyecto.'
  else if (description.length > PROJECT_LIMITS.description) {
    errors.description = `La descripción admite hasta ${PROJECT_LIMITS.description} caracteres.`
  }

  if (stack.length > PROJECT_LIMITS.stackItems) {
    errors.stack = `Indica como máximo ${PROJECT_LIMITS.stackItems} tecnologías.`
  } else if (stack.some((item) => item.length > PROJECT_LIMITS.stackItemLength)) {
    errors.stack = `Cada tecnología admite hasta ${PROJECT_LIMITS.stackItemLength} caracteres.`
  }

  if (!(PROJECT_SOURCE_TYPES as readonly string[]).includes(values.sourceType)) {
    errors.sourceType = 'Selecciona una fuente válida.'
  }

  if (sourceUrl.length > PROJECT_LIMITS.sourceUrl) {
    errors.sourceUrl = `El enlace admite hasta ${PROJECT_LIMITS.sourceUrl} caracteres.`
  } else if (sourceUrl && safeHttpUrl(sourceUrl) === null) {
    errors.sourceUrl = 'El enlace debe empezar por http:// o https://.'
  } else if (!sourceUrl && (values.sourceType === 'github' || values.sourceType === 'portfolio')) {
    errors.sourceUrl = 'Indica el enlace de la fuente seleccionada.'
  }

  if (!isRealDate(values.projectDate)) {
    errors.projectDate = 'Indica una fecha válida.'
  }

  if (Object.keys(errors).length > 0) return { ok: false, errors }

  return {
    ok: true,
    payload: {
      name,
      role,
      description,
      stack,
      source_type: values.sourceType,
      source_url: sourceUrl || null,
      project_date: values.projectDate,
    },
  }
}

/** Más recientes primero; a igual fecha, el último creado. */
export function sortProjects(projects: readonly Project[]): Project[] {
  return [...projects].sort(
    (a, b) => b.project_date.localeCompare(a.project_date) || b.id - a.id,
  )
}

export function formatProjectDate(isoDate: string): string {
  const parsed = new Date(`${isoDate}T00:00:00Z`)
  if (Number.isNaN(parsed.getTime())) return isoDate
  return new Intl.DateTimeFormat('es-ES', { dateStyle: 'medium', timeZone: 'UTC' }).format(parsed)
}
