/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { readTaxonomy } from '../../scripts/sync-taxonomy.mjs'
import { SKILL_TAXONOMY } from './skillTaxonomy'

describe('copia de la taxonomía v1', () => {
  it('coincide con el catálogo del backend (si falla: npm run taxonomy:sync)', () => {
    const csv = readFileSync(
      fileURLToPath(
        new URL('../../../backend/src/skillmatch/modules/skills/data/skills_v1.csv', import.meta.url),
      ),
      'utf8',
    )

    expect(SKILL_TAXONOMY).toEqual(readTaxonomy(csv))
  })

  it('tiene identificadores únicos', () => {
    const ids = SKILL_TAXONOMY.map((s) => s.canonicalId)
    expect(new Set(ids).size).toBe(ids.length)
  })
})
