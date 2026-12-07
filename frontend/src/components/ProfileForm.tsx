import type { FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import type { CandidateProfile } from '../api/candidates'

interface ProfileFormProps {
  profile: CandidateProfile | null
  displayName: string
  summary: string
  city: string
  languages: string
  error: string | null
  success: string | null
  isSaving: boolean
  onDisplayNameChange: (value: string) => void
  onSummaryChange: (value: string) => void
  onCityChange: (value: string) => void
  onLanguagesChange: (value: string) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
}

const COMMON_LANGUAGE_CODES = ['es', 'en', 'fr', 'pt', 'de', 'it'] as const

const LANGUAGE_NAME_TO_CODE: Record<string, string> = {
  español: 'es', ingles: 'en', inglés: 'en', frances: 'fr', francés: 'fr', portugues: 'pt', portugués: 'pt',
  aleman: 'de', alemán: 'de', italiano: 'it', catalan: 'ca', catalán: 'ca', euskera: 'eu', gallego: 'gl', valenciano: 'ca',
}

function normalizeLanguage(value: string): string {
  const v = value.trim().toLowerCase()
  return LANGUAGE_NAME_TO_CODE[v] ?? v
}

function parseLanguages(value: string): string[] {
  return value
    .split(',')
    .map((item) => normalizeLanguage(item))
    .filter(Boolean)
}

export function ProfileForm({
  profile,
  displayName,
  summary,
  city,
  languages,
  error,
  success,
  isSaving,
  onDisplayNameChange,
  onSummaryChange,
  onCityChange,
  onLanguagesChange,
  onSubmit,
}: ProfileFormProps) {
  const { t } = useTranslation('candidate')
  const selected = parseLanguages(languages)
  const customLanguages = selected.filter((code) => !COMMON_LANGUAGE_CODES.includes(code as (typeof COMMON_LANGUAGE_CODES)[number]))

  function toggleLanguage(code: string) {
    const next = selected.includes(code)
      ? selected.filter((item) => item !== code)
      : [...selected, code]
    onLanguagesChange(next.join(', '))
  }

  function handleCustomLanguagesChange(value: string) {
    const custom = parseLanguages(value)
    const commonSelected = selected.filter((code) => COMMON_LANGUAGE_CODES.includes(code as (typeof COMMON_LANGUAGE_CODES)[number]))
    onLanguagesChange([...commonSelected, ...custom].join(', '))
  }

  return (
    <form className="auth-form" onSubmit={onSubmit}>
      <label className="field">
        {t('profileForm.publicName')}
        <input
          type="text"
          value={displayName}
          onChange={(event) => onDisplayNameChange(event.target.value)}
          maxLength={80}
          minLength={1}
          required
          autoComplete="nickname"
        />
      </label>

      <label className="field">
        {t('profileForm.summary')}
        <textarea
          value={summary}
          onChange={(event) => onSummaryChange(event.target.value)}
          maxLength={2000}
          rows={5}
          placeholder={t('profileForm.summaryPlaceholder')}
        />
      </label>

      <label className="field">
        {t('profileForm.city')}
        <input
          type="text"
          value={city}
          onChange={(event) => onCityChange(event.target.value)}
          maxLength={100}
          placeholder={t('profileForm.cityPlaceholder')}
        />
      </label>

      <fieldset className="field">
        <legend>{t('profileForm.languages')}</legend>
        <p className="muted">{t('profileForm.languagesHint')}</p>
        <div className="hero-actions" role="group" aria-label={t('profileForm.languagesAria')}>
          {COMMON_LANGUAGE_CODES.map((code) => {
            const checked = selected.includes(code)
            return (
              <label key={code} className="btn btn--ghost" style={{ cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggleLanguage(code)}
                  style={{ marginRight: '0.4rem' }}
                />
                {t('profileForm.lang.' + code)}
              </label>
            )
          })}
        </div>
        <label className="field">
          {t('profileForm.otherLanguage')}
          <input
            type="text"
            aria-label={t('profileForm.languages')}
            value={customLanguages.join(', ')}
            onChange={(event) => handleCustomLanguagesChange(event.target.value)}
            placeholder={t('profileForm.otherLanguagePlaceholder')}
          />
          <span className="muted">{t('profileForm.otherLanguageHelp')}</span>
        </label>
      </fieldset>

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      {success && <p role="status">{success}</p>}

      <button className="btn btn--primary" type="submit" disabled={isSaving}>
        {isSaving ? t('profileForm.saving') : profile ? t('profileForm.saveChanges') : t('profileForm.createProfile')}
      </button>
    </form>
  )
}
