import { useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import type { GitHubRepositoryPreview, ProjectCreatePayload, ProjectSourceType } from '../types/projects'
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
  accessToken?: string | null
  onPreviewGitHub?: (token: string, url: string) => Promise<GitHubRepositoryPreview>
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

export function ProjectForm({ onSubmit, accessToken, onPreviewGitHub }: ProjectFormProps) {
  const { t } = useTranslation('candidate')
  const [values, setValues] = useState<ProjectFormValues>(() => emptyProjectForm(todayIso()))
  const [errors, setErrors] = useState<ProjectFormErrors>({})
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [repositoryUrl, setRepositoryUrl] = useState('')
  const [previewing, setPreviewing] = useState(false)
  const [previewMessage, setPreviewMessage] = useState<string | null>(null)
  const [suggestionsApplied, setSuggestionsApplied] = useState(false)
  const [touchedFields, setTouchedFields] = useState<Set<ProjectFormField>>(() => new Set())

  async function handlePreview() {
    if (!accessToken || !onPreviewGitHub || previewing) return
    setPreviewing(true)
    setPreviewMessage(null)
    try {
      const preview = await onPreviewGitHub(accessToken, repositoryUrl)
      if (!preview.available) {
        setPreviewMessage(preview.manual_entry_message ?? t('projectForm.previewNoData'))
        return
      }
      setValues((current) => ({
        ...current,
        name: touchedFields.has('name') || current.name.trim() ? current.name : preview.name ?? current.name,
        description: touchedFields.has('description') || current.description.trim()
          ? current.description
          : [
              preview.description,
              preview.readme,
              preview.topics.length ? `GitHub topics: ${preview.topics.join(', ')}` : null,
            ].filter(Boolean).join('\n\n').slice(0, PROJECT_LIMITS.description),
        stack: touchedFields.has('stack') || current.stack.trim() ? current.stack : (preview.languages.length ? preview.languages : [preview.primary_language].filter(Boolean)).join(', '),
        sourceType: touchedFields.has('sourceType') ? current.sourceType : 'github',
        sourceUrl: touchedFields.has('sourceUrl') || current.sourceUrl.trim() ? current.sourceUrl : preview.repository_url,
        projectDate: touchedFields.has('projectDate')
          ? current.projectDate
          : (preview.pushed_at ?? preview.created_at ?? '').slice(0, 10) || current.projectDate,
      }))
      setSuggestionsApplied(true)
      setPreviewMessage(t('projectForm.previewApplied'))
    } catch {
      setPreviewMessage(t('projectForm.previewFailed'))
    } finally {
      setPreviewing(false)
    }
  }

  function update<K extends ProjectFormField>(field: K, value: ProjectFormValues[K]) {
    setTouchedFields((current) => new Set(current).add(field))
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
      setTouchedFields(new Set())
      setSuggestionsApplied(false)
    } catch (error) {
      setSubmitError(error instanceof Error ? error.message : t('projectForm.saveError'))
    } finally {
      setSubmitting(false)
    }
  }

  const errorEntries = (Object.keys(errors) as ProjectFormField[]).filter((f) => errors[f])

  return (
    <form className="auth-form project-form" onSubmit={handleSubmit} noValidate>
      {accessToken && onPreviewGitHub && (
        <fieldset className="field github-preview">
          <legend>{t('projectForm.githubLegend')}</legend>
          <label htmlFor="github-repository-url">{t('projectForm.githubUrl')}</label>
          <input id="github-repository-url" type="url" inputMode="url" value={repositoryUrl}
            onChange={(event) => setRepositoryUrl(event.target.value)} disabled={previewing || submitting}
            placeholder="https://github.com/usuario/proyecto" />
          <button type="button" className="btn" onClick={handlePreview}
            disabled={previewing || submitting || !repositoryUrl.trim()}>
            {previewing ? 'Consultando…' : 'Obtener sugerencias'}
          </button>
          {previewMessage && <p role="status">{previewMessage}</p>}
          {suggestionsApplied && <p className="muted">{t('projectForm.suggestionsEditable')}</p>}
        </fieldset>
      )}
      {errorEntries.length > 0 && (
        <div className="form-error" role="alert">
          <p>{t('projectForm.reviewMarked')}</p>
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
        {t('projectForm.name')}
        <input
          id={FIELD_IDS.name}
          type="text"
          value={values.name}
          disabled={submitting || previewing}
          maxLength={PROJECT_LIMITS.name}
          onChange={text('name')}
          aria-invalid={Boolean(errors.name)}
          aria-describedby={describedBy('name')}
          required
        />
        {fieldError('name')}
      </label>

      <label className="field" htmlFor={FIELD_IDS.role}>
        {t('projectForm.role')}
        <input
          id={FIELD_IDS.role}
          type="text"
          value={values.role}
          disabled={submitting || previewing}
          maxLength={PROJECT_LIMITS.role}
          onChange={text('role')}
          aria-invalid={Boolean(errors.role)}
          aria-describedby={describedBy('role')}
          required
        />
        {fieldError('role')}
      </label>

      <label className="field" htmlFor={FIELD_IDS.description}>
        {t('projectForm.description')}
        <textarea
          id={FIELD_IDS.description}
          rows={5}
          value={values.description}
          disabled={submitting || previewing}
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
          disabled={submitting || previewing}
          onChange={text('stack')}
          aria-invalid={Boolean(errors.stack)}
          aria-describedby={describedBy('stack')}
        />
        <span className="muted field-hint">{t('projectForm.stackHint')}</span>
        {fieldError('stack')}
      </label>

      <label className="field" htmlFor={FIELD_IDS.sourceType}>
        Fuente
        <select
          id={FIELD_IDS.sourceType}
          value={values.sourceType}
          disabled={submitting || previewing}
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
        {t('projectForm.sourceUrl')}
        <input
          id={FIELD_IDS.sourceUrl}
          type="url"
          inputMode="url"
          value={values.sourceUrl}
          disabled={submitting || previewing}
          maxLength={PROJECT_LIMITS.sourceUrl}
          onChange={text('sourceUrl')}
          aria-invalid={Boolean(errors.sourceUrl)}
          aria-describedby={describedBy('sourceUrl')}
        />
        <span className="muted field-hint">
          {t('projectForm.sourceUrlHint')}
        </span>
        {fieldError('sourceUrl')}
      </label>

      <label className="field" htmlFor={FIELD_IDS.projectDate}>
        {t('projectForm.projectDate')}
        <input
          id={FIELD_IDS.projectDate}
          type="date"
          value={values.projectDate}
          disabled={submitting || previewing}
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

      <button type="submit" className="btn btn--primary" disabled={submitting || previewing}>
        {submitting ? t('projectForm.saving') : t('projectForm.save')}
      </button>
    </form>
  )
}
