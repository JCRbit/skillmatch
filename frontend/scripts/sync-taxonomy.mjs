// Regenera src/data/skillTaxonomy.ts a partir del catálogo del backend (taxonomía v1).
//
//   npm run taxonomy:sync
//
// El backend no expone la taxonomía por API; la pantalla de corrección de evidencias necesita
// los identificadores canónicos válidos. src/data/skillTaxonomy.test.ts comprueba la sincronización.
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

const CSV_URL = new URL(
  '../../backend/src/skillmatch/modules/skills/data/skills_v1.csv',
  import.meta.url,
)
const OUT_URL = new URL('../src/data/skillTaxonomy.ts', import.meta.url)

export function parseCsv(text) {
  const rows = []
  let row = []
  let field = ''
  let quoted = false
  let afterQuote = false
  const source = text.replace(/^\uFEFF/, '')

  const finishField = () => {
    row.push(field)
    field = ''
    afterQuote = false
  }

  const finishRow = () => {
    finishField()
    rows.push(row)
    row = []
  }

  for (let i = 0; i < source.length; i += 1) {
    const char = source[i]

    if (quoted) {
      if (char === '"' && source[i + 1] === '"') {
        field += '"'
        i += 1
      } else if (char === '"') {
        quoted = false
        afterQuote = true
      } else {
        field += char
      }
      continue
    }

    if (afterQuote) {
      if (char === ',') {
        finishField()
      } else if (char === '\n' || char === '\r') {
        if (char === '\r' && source[i + 1] === '\n') i += 1
        finishRow()
      } else {
        throw new Error(`CSV inválido: carácter inesperado después de cerrar comillas (posición ${i}).`)
      }
      continue
    }

    if (char === '"') {
      if (field !== '') {
        throw new Error(`CSV inválido: comillas dentro de un campo sin escapar (posición ${i}).`)
      }
      quoted = true
    } else if (char === ',') {
      finishField()
    } else if (char === '\n' || char === '\r') {
      if (char === '\r' && source[i + 1] === '\n') i += 1
      finishRow()
    } else {
      field += char
    }
  }

  if (quoted) {
    throw new Error('CSV inválido: campo entre comillas sin cerrar.')
  }

  if (field !== '' || row.length > 0 || afterQuote) {
    finishRow()
  }

  return rows
}

export function readTaxonomy(csvText) {
  const [header, ...rows] = parseCsv(csvText)

  if (!header) {
    throw new Error('Taxonomía inválida: el CSV está vacío.')
  }

  const required = ['category', 'canonical_id', 'skill']
  const indexes = Object.fromEntries(
    required.map((name) => {
      const matches = header.reduce((found, value, index) => {
        if (value === name) found.push(index)
        return found
      }, [])
      if (matches.length !== 1) {
        throw new Error(`Taxonomía inválida: se requiere exactamente una columna "${name}".`)
      }
      return [name, matches[0]]
    }),
  )

  return rows
    .filter((r) => r.some((value) => value.trim() !== ''))
    .map((r, index) => {
      if (r.length !== header.length) {
        throw new Error(
          `Taxonomía inválida: la fila ${index + 2} tiene ${r.length} campos; se esperaban ${header.length}.`,
        )
      }

      const entry = {
        canonicalId: r[indexes.canonical_id],
        label: r[indexes.skill],
        category: r[indexes.category],
      }

      for (const [field, value] of Object.entries(entry)) {
        if (value.trim() === '') {
          throw new Error(
            `Taxonomía inválida: el campo "${field}" está vacío en la fila ${index + 2}.`,
          )
        }
      }

      return entry
    })
}

export function renderModule(skills) {
  const lines = skills.map(
    (s) =>
      `  { canonicalId: ${JSON.stringify(s.canonicalId)}, label: ${JSON.stringify(s.label)}, category: ${JSON.stringify(s.category)} },`,
  )
  return `// Generado por scripts/sync-taxonomy.mjs desde backend/.../skills/data/skills_v1.csv.
// No editar a mano: ejecuta \`npm run taxonomy:sync\`.

export interface TaxonomySkill {
  canonicalId: string
  label: string
  category: string
}

export const SKILL_TAXONOMY: readonly TaxonomySkill[] = [
${lines.join('\n')}
]
`
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const skills = readTaxonomy(readFileSync(CSV_URL, 'utf8'))
  writeFileSync(OUT_URL, renderModule(skills))
  console.log(`skillTaxonomy.ts regenerado con ${skills.length} skills.`)
}
