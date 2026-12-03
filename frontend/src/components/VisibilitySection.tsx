import type { FormEvent } from 'react'

interface VisibilitySectionProps {
  discoverable: boolean
  showLocation: boolean
  isSaving: boolean
  error: string | null
  success: string | null
  onDiscoverableChange: (value: boolean) => void
  onShowLocationChange: (value: boolean) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
}

export function VisibilitySection({
  discoverable,
  showLocation,
  isSaving,
  error,
  success,
  onDiscoverableChange,
  onShowLocationChange,
  onSubmit,
}: VisibilitySectionProps) {
  return (
    <section aria-labelledby="visibility-heading">
      <h2 id="visibility-heading">Control de visibilidad</h2>

      <p className="muted">
        Decide qué información de tu perfil puede mostrarse a las empresas.
      </p>

      <form className="auth-form" onSubmit={onSubmit}>
        <label className="field">
          <input
            type="checkbox"
            checked={discoverable}
            onChange={(event) => onDiscoverableChange(event.target.checked)}
            disabled={isSaving}
          />
          Permitir que las empresas descubran mi perfil
        </label>

        <label className="field">
          <input
            type="checkbox"
            checked={showLocation}
            onChange={(event) => onShowLocationChange(event.target.checked)}
            disabled={isSaving}
          />
          Mostrar mi ubicación
        </label>

        {error && <p className="form-error" role="alert">{error}</p>}

        {success && <p role="status">{success}</p>}

        <button
          className="btn btn--primary"
          type="submit"
          disabled={isSaving}
        >
          {isSaving ? 'Guardando...' : 'Guardar visibilidad'}
        </button>
      </form>
    </section>
  )
}
