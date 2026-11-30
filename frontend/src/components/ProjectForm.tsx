import { useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import type { ProjectCreatePayload, ProjectSourceType } from '../types/projects'
import { PROJECT_LIMITS, PROJECT_SOURCE_TYPES } from '../types/projects'
import {
  emptyProjectForm,
  SOURCE_TYPE_LABELS,
  todayIso,
  validateProjectForm,
} from '../utils/projectForm'
import type { ProjectFormErrors, ProjectFormField, ProjectFormValues } from '../utils/projectForm'

interface ProjectFormProps {
  /** Debe lanzar un `Error` con mensaje legible si el servidor rechaza el proyecto. */
  onSubmit: (payload: ProjectCreatePayload) => Promise<void>
}

type TextField = Exclude<ProjectFormField, 'sourceType'>

const FIELD_IDS: Record<ProjectFormField, string> = {
  name: 'project-name',
  role: 'project-role',
  description: 'project-description',
  stack: 'project-stack',
  sourceType: 'project-source-type',
  sourceUrl: 'project-source-url',
  projectDate: 'project-date',
}

export function ProjectForm({ onSubmit }: ProjectFormProps) {
  const [values, setValues] = useState<ProjectFormValues>(() => emptyProjectForm(todayIso()))
  const [errors, setErrors] = useState<ProjectFormErrors>({})
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  function update<K extends ProjectFormField>(field: K, value: ProjectFormValues[K]) {
    setValues((current) => ({ ...current, [field]: value }))
  }

  const text =
    (field: TextField) => (event: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      update(field, event.target.value)

  function describedBy(field: ProjectFormField): string | undefined {
    return errors[field] ? `${FIELD_IDS[field]}-error` : undefined
  }

  function fieldError(field: ProjectFormField) {
    const message = errors[field]
    return message ? (
      <span id={`${FIELD_IDS[field]}-error`} className="field-error">
        {message}
      </span>
    ) : null
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting) return

    setSubmitError(null)
    const result = validateProjectForm(values)
    if (result.ok === false) {
      setErrors(result.errors)
      return
    }
    setErrors({})

    setSubmitting(true)
    try {
      await onSubmit(result.payload)
      setValues(emptyProjectForm(todayIso()))
    } catch (error) {
      setSubmitError(error instanceof Error ? error.message : 'No se pudo guardar el proyecto.')
    } finally {
      setSubmitting(false)
    }
  }

  const errorEntries = (Object.keys(errors) as ProjectFormField[]).filter((f) => errors[f])

  return (
    <form className="auth-form project-form" onSubmit={handleSubmit} noValidate>
      {errorEntries.length > 0 && (
        <div className="form-error" role="alert">
          <p>Revisa los campos marcados:</p>
          <ul>
            {errorEntries.map((field) => (
              <li key={field}>
                <a href={`#${FIELD_IDS[field]}`}>{errors[field]}</a>
              </li>
            ))}
          </ul>
        </div>
      )}

      <label className="field" htmlFor={FIELD_IDS.name}>
        Nombre del proyecto *
        <input
          id={FIELD_IDS.name}
          type="text"
          value={values.name}
          disabled={submitting}
          maxLength={PROJECT_LIMITS.name}
          onChange={text('name')}
          aria-invalid={Boolean(errors.name)}
          aria-describedby={describedBy('name')}
          required
        />
        {fieldError('name')}
      </label>

      <label className="field" htmlFor={FIELD_IDS.role}>
        Tu rol *
        <input
          id={FIELD_IDS.role}
          type="text"
          value={values.role}
          disabled={submitting}
          maxLength={PROJECT_LIMITS.role}
          onChange={text('role')}
          aria-invalid={Boolean(errors.role)}
          aria-describedby={describedBy('role')}
          required
        />
        {fieldError('role')}
      </label>

      <label className="field" htmlFor={FIELD_IDS.description}>
        Descripción *
        <textarea
          id={FIELD_IDS.description}
          rows={5}
          value={values.description}
          disabled={submitting}
          maxLength={PROJECT_LIMITS.description}
          onChange={text('description')}
          aria-invalid={Boolean(errors.description)}
          aria-describedby={describedBy('description')}
          required
        />
        <span className="muted field-hint">
          Qué hiciste y con qué tecnologías. No incluyas datos personales de terceros, contraseñas
          ni tokens.
        </span>
        {fieldError('description')}
      </label>

      <label className="field" htmlFor={FIELD_IDS.stack}>
        Stack
        <input
          id={FIELD_IDS.stack}
          type="text"
          value={values.stack}
          disabled={submitting}
          onChange={text('stack')}
          aria-invalid={Boolean(errors.stack)}
          aria-describedby={describedBy('stack')}
        />
        <span className="muted field-hint">Separa las tecnologías con comas: Python, FastAPI, SQL.</span>
        {fieldError('stack')}
      </label>

      <label className="field" htmlFor={FIELD_IDS.sourceType}>
        Fuente
        <select
          id={FIELD_IDS.sourceType}
          value={values.sourceType}
          disabled={submitting}
          onChange={(event) => update('sourceType', event.target.value as ProjectSourceType)}
        >
          {PROJECT_SOURCE_TYPES.map((type) => (
            <option key={type} value={type}>
              {SOURCE_TYPE_LABELS[type]}
            </option>
          ))}
        </select>
      </label>

      <label className="field" htmlFor={FIELD_IDS.sourceUrl}>
        Enlace de la fuente
        <input
          id={FIELD_IDS.sourceUrl}
          type="url"
          inputMode="url"
          value={values.sourceUrl}
          disabled={submitting}
          maxLength={PROJECT_LIMITS.sourceUrl}
          onChange={text('sourceUrl')}
          aria-invalid={Boolean(errors.sourceUrl)}
          aria-describedby={describedBy('sourceUrl')}
        />
        <span className="muted field-hint">
          Solo se guarda el enlace: SkillMatch no descarga ni ejecuta tu código.
        </span>
        {fieldError('sourceUrl')}
      </label>

      <label className="field" htmlFor={FIELD_IDS.projectDate}>
        Fecha del proyecto *
        <input
          id={FIELD_IDS.projectDate}
          type="date"
          value={values.projectDate}
          disabled={submitting}
          onChange={text('projectDate')}
          aria-invalid={Boolean(errors.projectDate)}
          aria-describedby={describedBy('projectDate')}
          required
        />
        {fieldError('projectDate')}
      </label>

      {submitError && (
        <p className="form-error" role="alert">
          {submitError}
        </p>
      )}

      <button type="submit" className="btn btn--primary" disabled={submitting}>
        {submitting ? 'Guardando…' : 'Guardar proyecto'}
      </button>
    </form>
  )
}
