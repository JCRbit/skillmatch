/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import {
  EVIDENCE_ACTIONS,
  EVIDENCE_LIMITS,
  EVIDENCE_STATUSES,
  PROJECT_LIMITS,
  PROJECT_SOURCE_TYPES,
} from '../types/projects'

// Protege el contrato escrito a mano en types/projects.ts contra el OpenAPI del backend.
interface Schema {
  type?: string
  enum?: string[]
  maxLength?: number
  maxItems?: number
  items?: Schema
  anyOf?: Schema[]
  required?: string[]
  properties?: Record<string, Schema>
}
interface OpenApi {
  paths: Record<string, Record<string, unknown>>
  components: { schemas: Record<string, Schema> }
}

const spec = JSON.parse(
  readFileSync(
    fileURLToPath(new URL('../../../backend/openapi.json', import.meta.url)),
    'utf8',
  ).replace(/^\uFEFF/, ''),
) as OpenApi

const schemas = spec.components.schemas

function maxLengthOf(schema: Schema): number | undefined {
  return schema.maxLength ?? schema.anyOf?.find((s) => s.maxLength !== undefined)?.maxLength
}

describe('contrato de proyectos y evidencias con backend/openapi.json', () => {
  it('expone los endpoints que usa el cliente', () => {
    const base = '/api/v1/candidates/me/projects'
    expect(Object.keys(spec.paths[base])).toEqual(expect.arrayContaining(['get', 'post']))
    expect(Object.keys(spec.paths[`${base}/{project_id}/evidences`])).toContain('get')
    expect(Object.keys(spec.paths[`${base}/{project_id}/evidences/{evidence_id}`])).toContain(
      'patch',
    )
    expect(
      Object.keys(spec.paths[`${base}/{project_id}/evidences/{evidence_id}/audit`]),
    ).toContain('get')

    const reviewPath = `${base}/{project_id}/evidences/{evidence_id}`
    const reviewOperation = spec.paths[reviewPath].patch as {
      responses?: Record<string, unknown>
    }
    expect(reviewOperation.responses).toHaveProperty('409')
  })

  it('coincide en enumerados', () => {
    expect(schemas.ProjectSourceType.enum).toEqual([...PROJECT_SOURCE_TYPES])
    expect(schemas.EvidenceStatus.enum).toEqual([...EVIDENCE_STATUSES])
    expect(schemas.EvidenceReviewRequest.properties?.action.enum).toEqual([...EVIDENCE_ACTIONS])
    expect(schemas.EvidenceAuditRead.properties?.action.type).toBe('string')
  })

  it('coincide en los límites de un proyecto', () => {
    const props = schemas.CandidateProjectCreate.properties ?? {}
    expect(maxLengthOf(props.name)).toBe(PROJECT_LIMITS.name)
    expect(maxLengthOf(props.role)).toBe(PROJECT_LIMITS.role)
    expect(maxLengthOf(props.description)).toBe(PROJECT_LIMITS.description)
    expect(maxLengthOf(props.source_url)).toBe(PROJECT_LIMITS.sourceUrl)
    expect(props.stack.maxItems).toBe(PROJECT_LIMITS.stackItems)
    expect(props.stack.items?.maxLength).toBe(PROJECT_LIMITS.stackItemLength)
  })

  it('coincide en los límites de una revisión', () => {
    const props = schemas.EvidenceReviewRequest.properties ?? {}
    expect(maxLengthOf(props.matched_term)).toBe(EVIDENCE_LIMITS.matchedTerm)
    expect(maxLengthOf(props.note)).toBe(EVIDENCE_LIMITS.note)
  })

  it('las evidencias traen los campos que muestra la interfaz', () => {
    expect(schemas.EvidenceRead.required).toEqual(
      expect.arrayContaining(['id', 'canonical_id', 'skill_label', 'matched_term', 'source', 'status', 'note']),
    )
  })
})
