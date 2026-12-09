import { useState } from 'react'
import { generateProfileAssistance, type ProfileAssistance } from '../api/agentAssist'

interface ProfileAssistanceSectionProps {
  accessToken: string
}

export function ProfileAssistanceSection({
  accessToken,
}: ProfileAssistanceSectionProps) {
  const [result, setResult] = useState<ProfileAssistance | null>(null)
  const [draft, setDraft] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleGenerate() {
    setIsLoading(true)
    setError(null)

    try {
      const assistance = await generateProfileAssistance(accessToken)
      setResult(assistance)
      setDraft(assistance.cover_letter_draft)
    } catch (caughtError) {
      setError(
        caughtError instanceof Error
          ? caughtError.message
          : 'No se pudo generar la asistencia del perfil.',
      )
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <section aria-labelledby="profile-assistance-heading">
      <h2 id="profile-assistance-heading">Asistente de perfil</h2>

      <p className="muted">
        Obtén sugerencias y un borrador de carta basados exclusivamente
        en los datos que has declarado en tu perfil.
      </p>

      <button
        type="button"
        className="btn btn--primary"
        onClick={() => void handleGenerate()}
        disabled={isLoading}
      >
        {isLoading ? 'Generando...' : 'Generar sugerencias y borrador'}
      </button>

      {error && <p className="form-error" role="alert">{error}</p>}

      {result && (
        <>
          <div aria-live="polite">
            <h3>Sugerencias de mejora</h3>

            {result.suggestions.length === 0 ? (
              <p>No hay sugerencias pendientes para las secciones revisadas.</p>
            ) : (
              <ul>
                {result.suggestions.map((suggestion, index) => (
                  <li key={`${suggestion.section}-${index}`}>
                    <strong>{suggestion.suggestion}</strong>
                    <p className="muted">{suggestion.reason}</p>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <h3>Borrador de carta</h3>

          <label className="field">
            Puedes editar el texto antes de utilizarlo.
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              rows={12}
              maxLength={10000}
            />
          </label>

          <p className="muted" role="note">
            {result.disclaimer} Este borrador solo se muestra aquí:
            no se envía ni se guarda automáticamente.
          </p>
        </>
      )}
    </section>
  )
}
