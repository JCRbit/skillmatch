import type { FormEvent } from 'react'
import type { CandidateCrossFunctionalDeclaration } from '../api/candidates'

interface CrossFunctionalDeclarationSectionProps {
  declaration: CandidateCrossFunctionalDeclaration | null
  situationResponse: string
  collaborationResponse: string
  isLoading: boolean
  isSaving: boolean
  error: string | null
  success: string | null
  onSituationResponseChange: (value: string) => void
  onCollaborationResponseChange: (value: string) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
}

export function CrossFunctionalDeclarationSection({
  declaration,
  situationResponse,
  collaborationResponse,
  isLoading,
  isSaving,
  error,
  success,
  onSituationResponseChange,
  onCollaborationResponseChange,
  onSubmit,
}: CrossFunctionalDeclarationSectionProps) {
  return (
    <section aria-labelledby="cross-functional-heading">
      <h2 id="cross-functional-heading">Experiencia transversal</h2>

      <p className="muted">
        Comparte experiencias de estudios, actividades personales,
        voluntariado o proyectos. Tus respuestas se guardan como una
        declaración personal, separada de las evidencias observadas.
      </p>

      <p>
        <strong>Declaración</strong>
      </p>

      {isLoading && <p role="status">Cargando declaración...</p>}

      <form className="auth-form" onSubmit={onSubmit}>
        <label className="field">
          Piensa en una situación fuera de un empleo tecnológico (estudios,
          actividades personales, voluntariado, proyectos, etc.) en la que
          tuvieras que organizar una tarea o resolver un problema. ¿Cuál era
          la situación, qué responsabilidad asumiste y qué hiciste para
          resolverla?
          <textarea
            value={situationResponse}
            onChange={(event) => onSituationResponseChange(event.target.value)}
            maxLength={3000}
            rows={5}
            required
            disabled={isLoading || isSaving}
          />
        </label>

        <label className="field">
          Durante esa experiencia, ¿tuviste que colaborar con otras personas,
          aprender algo nuevo o adaptarte a un cambio? Explica qué hiciste
          concretamente y qué aprendiste de esa situación.
          <textarea
            value={collaborationResponse}
            onChange={(event) =>
              onCollaborationResponseChange(event.target.value)
            }
            maxLength={3000}
            rows={5}
            required
            disabled={isLoading || isSaving}
          />
        </label>

        {error && <p className="form-error" role="alert">{error}</p>}
        {success && <p role="status">{success}</p>}

        <button
          className="btn btn--primary"
          type="submit"
          disabled={isLoading || isSaving}
        >
          {isSaving
            ? 'Guardando...'
            : declaration
              ? 'Actualizar declaración'
              : 'Guardar declaración'}
        </button>
      </form>
    </section>
  )
}
