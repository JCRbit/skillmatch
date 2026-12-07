import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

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

export const LOCALE_STORAGE_KEY = 'skillmatch.locale'
export const SUPPORTED_LOCALES = ['es', 'en'] as const
export type SupportedLocale = (typeof SUPPORTED_LOCALES)[number]
export const DEFAULT_LOCALE: SupportedLocale = 'es'

export function normalizeLocale(value: string | null | undefined): SupportedLocale | null {
  if (!value) return null
  const lower = value.toLowerCase()
  if (lower.startsWith('es')) return 'es'
  if (lower.startsWith('en')) return 'en'
  return null
}

export function getInitialLocale(): SupportedLocale {
  if (typeof window === 'undefined') return DEFAULT_LOCALE
  const stored = normalizeLocale(window.localStorage.getItem(LOCALE_STORAGE_KEY))
  if (stored) return stored
  const browser = normalizeLocale(window.navigator.language)
  return browser ?? DEFAULT_LOCALE
}

export function persistLocale(locale: SupportedLocale): void {
  if (typeof window === 'undefined') return
  window.localStorage.setItem(LOCALE_STORAGE_KEY, locale)
}

const resources = {
  es: {
    common: esCommon,
    auth: esAuth,
    candidate: esCandidate,
    company: esCompany,
    matching: esMatching,
  },
  en: {
    common: enCommon,
    auth: enAuth,
    candidate: enCandidate,
    company: enCompany,
    matching: enMatching,
  },
}

if (!i18n.isInitialized) {
  void i18n.use(initReactI18next).init({
    resources,
    lng: getInitialLocale(),
    fallbackLng: DEFAULT_LOCALE,
    supportedLngs: [...SUPPORTED_LOCALES],
    defaultNS: 'common',
    ns: ['common', 'auth', 'candidate', 'company', 'matching'],
    interpolation: { escapeValue: false },
    returnNull: false,
  })
}

export default i18n
