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

interface Schema {
  $ref?: string
  type?: string
  format?: string
  enum?: string[]
  maxLength?: number
  maxItems?: number
  items?: Schema
  anyOf?: Schema[]
  required?: string[]
  properties?: Record<string, Schema>
  additionalProperties?: boolean | Schema
}

interface MediaType {
  schema?: Schema
}

interface Operation {
  requestBody?: {
    content?: Record<string, MediaType>
  }
  responses?: Record<string, {
    content?: Record<string, MediaType>
  }>
}

type HttpMethod = 'get' | 'post' | 'patch' | 'delete'

interface OpenApi {
  paths: Record<string, Partial<Record<HttpMethod, Operation>>>
  components: { schemas: Record<string, Schema> }
}

const spec = JSON.parse(
  readFileSync(
    fileURLToPath(new URL('../../../backend/openapi.json', import.meta.url)),
    'utf8',
  ).replace(/^\uFEFF/, ''),
) as OpenApi

const schemas = spec.components.schemas
const base = '/api/v1/candidates/me/projects'

function getOperation(path: string, method: HttpMethod): Operation {
  const operation = spec.paths[path]?.[method]
  expect(operation, `${method.toUpperCase()} ${path}`).toBeDefined()
  return operation!
}

function requestSchema(path: string, method: HttpMethod): Schema {
  const schema = getOperation(path, method)
    .requestBody?.content?.['application/json']?.schema

  expect(schema, `request schema: ${method.toUpperCase()} ${path}`).toBeDefined()
  return schema!
}

function responseSchema(
  path: string,
  method: HttpMethod,
  status: string,
): Schema {
  const schema = getOperation(path, method)
    .responses?.[status]?.content?.['application/json']?.schema

  expect(schema, `response schema ${status}: ${method.toUpperCase()} ${path}`)
    .toBeDefined()

  return schema!
}

function maxLengthOf(schema: Schema): number | undefined {
  return schema.maxLength ?? schema.anyOf?.find((s) => s.maxLength !== undefined)?.maxLength
}

describe('contrato de proyectos y evidencias con backend/openapi.json', () => {
  it('vincula las operaciones con sus esquemas de petición y respuesta', () => {
    const detailPath = `${base}/{project_id}`
    const evidencePath = `${base}/{project_id}/evidences/{evidence_id}`
    const auditPath = `${evidencePath}/audit`

    expect(requestSchema(base, 'post').$ref).toBe(
      '#/components/schemas/CandidateProjectCreate',
    )
    expect(responseSchema(base, 'post', '201').$ref).toBe(
      '#/components/schemas/CandidateProjectWithProposalsRead',
    )

    const listResponse = responseSchema(base, 'get', '200')
    expect(listResponse.type).toBe('array')
    expect(listResponse.items?.$ref).toBe(
      '#/components/schemas/CandidateProjectRead',
    )

    expect(responseSchema(detailPath, 'get', '200').$ref).toBe(
      '#/components/schemas/CandidateProjectWithProposalsRead',
    )
    expect(requestSchema(detailPath, 'patch').$ref).toBe(
      '#/components/schemas/CandidateProjectUpdate',
    )
    expect(responseSchema(detailPath, 'patch', '200').$ref).toBe(
      '#/components/schemas/CandidateProjectWithProposalsRead',
    )

    expect(getOperation(detailPath, 'delete').responses?.['204']).toBeDefined()

    expect(requestSchema(evidencePath, 'patch').$ref).toBe(
      '#/components/schemas/EvidenceReviewRequest',
    )
    expect(responseSchema(evidencePath, 'patch', '200').$ref).toBe(
      '#/components/schemas/EvidenceRead',
    )
    expect(getOperation(evidencePath, 'patch').responses?.['409']).toBeDefined()

    const auditResponse = responseSchema(auditPath, 'get', '200')
    expect(auditResponse.type).toBe('array')
    expect(auditResponse.items?.$ref).toBe(
      '#/components/schemas/EvidenceAuditRead',
    )
  })

  it('mantiene las relaciones de evidencias dentro de un proyecto', () => {
    const project = schemas.CandidateProjectWithProposalsRead.properties ?? {}

    expect(project.evidence_proposals.type).toBe('array')
    expect(project.evidence_proposals.items?.$ref).toBe(
      '#/components/schemas/EvidenceProposalRead',
    )
    expect(project.evidences.type).toBe('array')
    expect(project.evidences.items?.$ref).toBe(
      '#/components/schemas/EvidenceRead',
    )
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

  it('rechaza propiedades adicionales en las peticiones', () => {
    expect(schemas.CandidateProjectCreate.additionalProperties).toBe(false)
    expect(schemas.CandidateProjectUpdate.additionalProperties).toBe(false)
    expect(schemas.EvidenceReviewRequest.additionalProperties).toBe(false)
  })

  it('mantiene los campos de evidencia que consume la interfaz', () => {
    expect(schemas.EvidenceRead.required).toEqual(
      expect.arrayContaining([
        'id',
        'canonical_id',
        'skill_label',
        'matched_term',
        'source',
        'status',
        'note',
        'created_at',
        'updated_at',
      ]),
    )
  })

  it('mantiene la estructura y los estados de las entradas de auditoría', () => {
    const audit = schemas.EvidenceAuditRead
    const props = audit.properties ?? {}

    expect(audit.required).toEqual(
      expect.arrayContaining([
        'action',
        'from_status',
        'to_status',
        'before',
        'after',
        'created_at',
      ]),
    )
    expect(props.action.type).toBe('string')
    expect(props.from_status.$ref).toBe('#/components/schemas/EvidenceStatus')
    expect(props.to_status.$ref).toBe('#/components/schemas/EvidenceStatus')
    expect(props.before.type).toBe('object')
    expect(props.after.type).toBe('object')
    expect(props.before.additionalProperties).toBe(true)
    expect(props.after.additionalProperties).toBe(true)
    expect(props.created_at.format).toBe('date-time')
  })
})
