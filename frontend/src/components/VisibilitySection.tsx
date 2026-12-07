import type { FormEvent } from 'react'
import { useTranslation } from 'react-i18next'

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
  const { t } = useTranslation('candidate')
  return (
    <section aria-labelledby="visibility-heading">
      <h2 id="visibility-heading">{t('visibility.title')}</h2>

      <p className="muted">{t('visibility.description')}</p>

      <form className="auth-form" onSubmit={onSubmit}>
        <label className="field">
          <input
            type="checkbox"
            checked={discoverable}
            onChange={(event) => onDiscoverableChange(event.target.checked)}
            disabled={isSaving}
          />
          {t('visibility.discoverable')}
        </label>

        <label className="field">
          <input
            type="checkbox"
            checked={showLocation}
            onChange={(event) => onShowLocationChange(event.target.checked)}
            disabled={isSaving}
          />
          {t('visibility.showLocation')}
        </label>

        {error && <p className="form-error" role="alert">{error}</p>}

        {success && <p role="status">{success}</p>}

        <button className="btn btn--primary" type="submit" disabled={isSaving}>
          {isSaving ? t('visibility.saving') : t('visibility.save')}
        </button>
      </form>
    </section>
  )
}
