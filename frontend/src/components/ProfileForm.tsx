import type { FormEvent } from 'react'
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

const COMMON_LANGUAGES: { code: string; label: string }[] = [
  { code: 'es', label: 'Español' },
  { code: 'en', label: 'Inglés' },
  { code: 'fr', label: 'Francés' },
  { code: 'pt', label: 'Portugués' },
  { code: 'de', label: 'Alemán' },
  { code: 'it', label: 'Italiano' },
]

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
  const selected = parseLanguages(languages)
  const customLanguages = selected.filter(
    (code) => !COMMON_LANGUAGES.some((lang) => lang.code === code),
  )

  function toggleLanguage(code: string) {
    const next = selected.includes(code)
      ? selected.filter((item) => item !== code)
      : [...selected, code]
    onLanguagesChange(next.join(', '))
  }

  function handleCustomLanguagesChange(value: string) {
    const custom = parseLanguages(value)
    const commonSelected = selected.filter((code) =>
      COMMON_LANGUAGES.some((lang) => lang.code === code),
    )
    onLanguagesChange([...commonSelected, ...custom].join(', '))
  }

  return (
    <form className="auth-form" onSubmit={onSubmit}>
      <label className="field">
        Nombre público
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
        Descripción
        <textarea
          value={summary}
          onChange={(event) => onSummaryChange(event.target.value)}
          maxLength={2000}
          rows={5}
          placeholder="Cuéntanos brevemente tu perfil profesional"
        />
      </label>

      <label className="field">
        Ciudad
        <input
          type="text"
          value={city}
          onChange={(event) => onCityChange(event.target.value)}
          maxLength={100}
          placeholder="Ej. Madrid"
        />
      </label>

      <fieldset className="field">
        <legend>Idiomas</legend>
        <p className="muted">Selecciona los idiomas que hablas.</p>
        <div className="hero-actions" role="group" aria-label="Opciones de idioma">
          {COMMON_LANGUAGES.map((lang) => {
            const checked = selected.includes(lang.code)
            return (
              <label key={lang.code} className="btn btn--ghost" style={{ cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggleLanguage(lang.code)}
                  style={{ marginRight: '0.4rem' }}
                />
                {lang.label}
              </label>
            )
          })}
        </div>
        <label className="field">
          Otro idioma (opcional)
          <input
            type="text"
            aria-label="Idiomas"
            value={customLanguages.join(', ')}
            onChange={(event) => handleCustomLanguagesChange(event.target.value)}
            placeholder="Ej. Catalán, Euskera"
          />
          <span className="muted">
            Si falta algún idioma, escríbelo separado por comas.
          </span>
        </label>
      </fieldset>

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      {success && <p role="status">{success}</p>}

      <button className="btn btn--primary" type="submit" disabled={isSaving}>
        {isSaving ? 'Guardando...' : profile ? 'Guardar cambios' : 'Crear perfil'}
      </button>
    </form>
  )
}
