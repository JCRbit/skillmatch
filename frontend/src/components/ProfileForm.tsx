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

      <label className="field">
        Idiomas
        <input
          type="text"
          value={languages}
          onChange={(event) => onLanguagesChange(event.target.value)}
          placeholder="es, en"
        />
        <span className="muted">
          Introduce códigos ISO 639 separados por comas (por ejemplo, es, en).
        </span>
      </label>

      {error && <p className="form-error" role="alert">{error}</p>}
      {success && <p role="status">{success}</p>}

      <button
        className="btn btn--primary"
        type="submit"
        disabled={isSaving}
      >
        {isSaving
          ? 'Guardando...'
          : profile
            ? 'Guardar cambios'
            : 'Crear perfil'}
      </button>
    </form>
  )
}
