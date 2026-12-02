export interface TaxonomyEntry {
  canonicalId: string
  label: string
  category: string
}

export function parseCsv(text: string): string[][]
export function readTaxonomy(csvText: string): TaxonomyEntry[]
export function renderModule(skills: readonly TaxonomyEntry[]): string
