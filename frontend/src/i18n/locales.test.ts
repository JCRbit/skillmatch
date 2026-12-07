import { describe, expect, it } from 'vitest'
import enAuth from './locales/en/auth.json'
import enCandidate from './locales/en/candidate.json'
import enCommon from './locales/en/common.json'
import enCompany from './locales/en/company.json'
import enMatching from './locales/en/matching.json'
import esAuth from './locales/es/auth.json'
import esCandidate from './locales/es/candidate.json'
import esCommon from './locales/es/common.json'
import esCompany from './locales/es/company.json'
import esMatching from './locales/es/matching.json'

type JsonValue = string | number | boolean | null | JsonObject | JsonValue[]
type JsonObject = { [key: string]: JsonValue }

function flatten(obj: JsonObject, prefix = ''): Record<string, string> {
  const out: Record<string, string> = {}
  for (const [key, value] of Object.entries(obj)) {
    const path = prefix ? `${prefix}.${key}` : key
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      Object.assign(out, flatten(value as JsonObject, path))
    } else {
      out[path] = String(value)
    }
  }
  return out
}

const locales = {
  es: {
    common: esCommon as JsonObject,
    auth: esAuth as JsonObject,
    candidate: esCandidate as JsonObject,
    company: esCompany as JsonObject,
    matching: esMatching as JsonObject,
  },
  en: {
    common: enCommon as JsonObject,
    auth: enAuth as JsonObject,
    candidate: enCandidate as JsonObject,
    company: enCompany as JsonObject,
    matching: enMatching as JsonObject,
  },
}

describe('i18n locale parity', () => {
  const namespaces = Object.keys(locales.es) as Array<keyof typeof locales.es>

  it('has same namespaces in es and en', () => {
    expect(Object.keys(locales.en).sort()).toEqual(Object.keys(locales.es).sort())
  })

  for (const ns of namespaces) {
    it(`has same keys for ${ns}`, () => {
      const esKeys = Object.keys(flatten(locales.es[ns])).sort()
      const enKeys = Object.keys(flatten(locales.en[ns])).sort()
      expect(enKeys).toEqual(esKeys)
    })

    it(`has no empty values for ${ns}`, () => {
      for (const [key, value] of Object.entries(flatten(locales.es[ns]))) {
        expect(value.trim(), `es.${ns}.${key}`).not.toBe('')
      }
      for (const [key, value] of Object.entries(flatten(locales.en[ns]))) {
        expect(value.trim(), `en.${ns}.${key}`).not.toBe('')
      }
    })
  }
})
