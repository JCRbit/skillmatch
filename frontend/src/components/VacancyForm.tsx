import { useState } from 'react'
import type { FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import type {
  ContractType,
  SeniorityLevel,
  VacancyCreatePayload,
  VacancyStatus,
  WorkMode,
} from '../types/vacancy'

interface VacancyFormProps {
  onSubmitVacancy: (payload: VacancyCreatePayload) => Promise<void>
  isSubmitting?: boolean
}

const TEMPLATES = [
  {
    id: 'backend-jr',
    label: 'Backend Developer Junior',
    title: 'Backend Python Junior',
    description: 'Desarrollo de APIs y servicios backend con buenas prácticas, pruebas y trabajo en equipo.',
    seniority: 'junior' as SeniorityLevel,
    essential: ['Python', 'SQL', 'Git'],
    desirable: ['FastAPI', 'Docker', 'Testing'],
  },
  {
    id: 'frontend-jr',
    label: 'Frontend Developer Junior',
    title: 'Frontend React Junior',
    description: 'Construcción de interfaces accesibles y mantenibles con React y TypeScript.',
    seniority: 'junior' as SeniorityLevel,
    essential: ['JavaScript', 'React', 'HTML/CSS'],
    desirable: ['TypeScript', 'Testing', 'Git'],
  },
  {
    id: 'data-jr',
    label: 'Data Analyst Junior',
    title: 'Data Analyst Junior',
    description: 'Análisis de datos, reporting y apoyo a decisiones con SQL y visualización.',
    seniority: 'junior' as SeniorityLevel,
    essential: ['SQL', 'Excel', 'Análisis de datos'],
    desirable: ['Python', 'Power BI', 'Estadística'],
  },
  {
    id: 'qa-jr',
    label: 'QA Automation Junior',
    title: 'QA Automation Junior',
    description: 'Automatización de pruebas y aseguramiento de calidad en flujos web/API.',
    seniority: 'junior' as SeniorityLevel,
    essential: ['Testing', 'Git', 'SQL'],
    desirable: ['Playwright', 'Python', 'CI/CD'],
  },
]

const SUGGESTED_SKILLS = ['Python', 'SQL', 'Git', 'JavaScript', 'React', 'FastAPI', 'Docker', 'Testing', 'HTML/CSS', 'TypeScript']

export function VacancyForm({ onSubmitVacancy, isSubmitting = false }: VacancyFormProps) {
  const { t } = useTranslation('company')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [seniority, setSeniority] = useState<SeniorityLevel>('junior')

  const [essentialInput, setEssentialInput] = useState('')
  const [essentialSkills, setEssentialSkills] = useState<string[]>([])

  const [desirableInput, setDesirableInput] = useState('')
  const [desirableSkills, setDesirableSkills] = useState<string[]>([])

  const [location, setLocation] = useState('Madrid')
  const [workMode, setWorkMode] = useState<WorkMode>('hybrid')
  const [contractType, setContractType] = useState<ContractType>('full_time')
  const [salaryMin, setSalaryMin] = useState('')
  const [salaryMax, setSalaryMax] = useState('')
  const [salaryCurrency, setSalaryCurrency] = useState('EUR')
  const [status, setStatus] = useState<VacancyStatus>('open')

  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  function applyTemplate(templateId: string) {
    const t = TEMPLATES.find((x) => x.id === templateId)
    if (!t) return
    setTitle(t.title)
    setDescription(t.description)
    setSeniority(t.seniority)
    setEssentialSkills(t.essential)
    setDesirableSkills(t.desirable)
    setErrorMessage(null)
    setSuccessMessage(null)
  }

  function addEssentialSkill(value?: string) {
    const trimmed = (value ?? essentialInput).trim()
    if (!trimmed) return
    if (!essentialSkills.some((item) => item.toLowerCase() === trimmed.toLowerCase())) {
      setEssentialSkills((prev) => [...prev, trimmed])
    }
    setEssentialInput('')
  }

  function removeEssentialSkill(target: string) {
    setEssentialSkills((prev) => prev.filter((item) => item !== target))
  }

  function addDesirableSkill(value?: string) {
    const trimmed = (value ?? desirableInput).trim()
    if (!trimmed) return
    if (!desirableSkills.some((item) => item.toLowerCase() === trimmed.toLowerCase())) {
      setDesirableSkills((prev) => [...prev, trimmed])
    }
    setDesirableInput('')
  }

  function removeDesirableSkill(target: string) {
    setDesirableSkills((prev) => prev.filter((item) => item !== target))
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage(null)
    setSuccessMessage(null)

    const cleanTitle = title.trim()
    const cleanDescription = description.trim()
    const cleanLocation = location.trim()

    if (cleanTitle.length < 3) {
      setErrorMessage(t('vacancyForm.errors.titleMin'))
      return
    }
    if (cleanDescription.length < 15) {
      setErrorMessage(t('vacancyForm.errors.descriptionMin'))
      return
    }
    if (essentialSkills.length === 0) {
      setErrorMessage(t('vacancyForm.errors.essentialRequired'))
      return
    }

    const parsedMin = salaryMin.trim() === '' ? null : Number(salaryMin)
    const parsedMax = salaryMax.trim() === '' ? null : Number(salaryMax)

    if (
      (parsedMin !== null && (!Number.isFinite(parsedMin) || !Number.isInteger(parsedMin))) ||
      (parsedMax !== null && (!Number.isFinite(parsedMax) || !Number.isInteger(parsedMax)))
    ) {
      setErrorMessage(t('vacancyForm.errors.salaryInvalid'))
      return
    }
    if (parsedMin !== null && parsedMin < 0) {
      setErrorMessage(t('vacancyForm.errors.salaryMinNegative'))
      return
    }
    if (parsedMax !== null && parsedMax < 0) {
      setErrorMessage(t('vacancyForm.errors.salaryMaxNegative'))
      return
    }
    if (parsedMin !== null && parsedMax !== null && parsedMin > parsedMax) {
      setErrorMessage(t('vacancyForm.errors.salaryRange'))
      return
    }

    const hasSalary = parsedMin !== null || parsedMax !== null

    const payload: VacancyCreatePayload = {
      title: cleanTitle,
      description: cleanDescription,
      seniority,
      location: cleanLocation || null,
      work_mode: workMode,
      contract_type: contractType,
      salary_min: parsedMin,
      salary_max: parsedMax,
      salary_currency: hasSalary ? salaryCurrency : null,
      essential_skills: essentialSkills,
      desirable_skills: desirableSkills,
      status,
    }

    try {
      await onSubmitVacancy(payload)
      setSuccessMessage(t('vacancyForm.saved'))
      setTitle('')
      setDescription('')
      setEssentialSkills([])
      setDesirableSkills([])
      setSalaryMin('')
      setSalaryMax('')
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : t('vacancyForm.errors.unexpected'))
    }
  }

  return (
    <form className="auth-form" onSubmit={handleSubmit} noValidate>
      <div className="field">
        <span>{t('vacancyForm.quickTemplate')}</span>
        <div className="hero-actions">
          {TEMPLATES.map((tpl) => (
            <button key={tpl.id} type="button" className="btn btn--ghost" onClick={() => applyTemplate(tpl.id)}>
              {t(`vacancyForm.template.${tpl.id}.label`)}
            </button>
          ))}
        </div>
        <p className="muted">{t('vacancyForm.templateHint')}</p>
      </div>

      <details open className="form-section">
        <summary><strong>{t('vacancyForm.section1')}</strong></summary>

        <div className="form-grid">
          <label className="field">
            <span>{t('vacancyForm.titleLabel')}</span>
            <input
              type="text"
              name="title"
              placeholder={t('vacancyForm.titlePlaceholder')}
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              required
            />
          </label>

          <label className="field">
            <span>{t('vacancyForm.seniorityLabel')}</span>
            <select
              name="seniority"
              value={seniority}
              onChange={(event) => setSeniority(event.target.value as SeniorityLevel)}
            >
              <option value="junior">{t('vacancyForm.seniority.junior')}</option>
              <option value="mid">{t('vacancyForm.seniority.mid')}</option>
              <option value="senior">{t('vacancyForm.seniority.senior')}</option>
            </select>
          </label>
        </div>

        <label className="field">
          <span>{t('vacancyForm.descriptionLabel')}</span>
          <textarea
            name="description"
            rows={4}
            placeholder={t('vacancyForm.descriptionPlaceholder')}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            required
          />
        </label>
      </details>

      <details open className="form-section" data-testid="essential-requirements-section">
        <summary><strong>{t('vacancyForm.section2')}</strong></summary>
        <p className="muted">
          {t('vacancyForm.section2Hint')}
        </p>

        <div className="chip-group" role="group" aria-label={t('vacancyForm.essentialSuggestions')}>
          {SUGGESTED_SKILLS.map((s) => (
            <button key={s} type="button" className="btn btn--ghost" onClick={() => addEssentialSkill(s)} disabled={essentialSkills.some(x=>x.toLowerCase()===s.toLowerCase())}>{s}</button>
          ))}
        </div>
        <div className="tag-input-row">
          <input
            type="text"
            aria-label={t('vacancyForm.essentialNew')}
            placeholder={t('vacancyForm.essentialPlaceholder')}
            value={essentialInput}
            onChange={(event) => setEssentialInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault()
                addEssentialSkill()
              }
            }}
          />
          <button type="button" className="btn btn--secondary" onClick={() => addEssentialSkill()}>
            {t('vacancyForm.addEssential')}
          </button>
        </div>

        {essentialSkills.length > 0 ? (
          <ul className="tag-list" aria-label={t('vacancyForm.essentialList')}>
            {essentialSkills.map((req) => (
              <li key={req} className="tag-chip tag-essential">
                <span>{req}</span>
                <button
                  type="button"
                  aria-label={t('vacancyForm.removeEssential', { skill: req })}
                  onClick={() => removeEssentialSkill(req)}
                >
                  x
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">{t('vacancyForm.essentialEmpty')}</p>
        )}
      </details>

      <details open className="form-section" data-testid="desirable-requirements-section">
        <summary><strong>{t('vacancyForm.section3')}</strong></summary>
        <p className="muted">
          {t('vacancyForm.section3Hint')}
        </p>

        <div className="chip-group" role="group" aria-label={t('vacancyForm.desirableSuggestions')}>
          {SUGGESTED_SKILLS.map((s) => (
            <button key={s} type="button" className="btn btn--ghost" onClick={() => addDesirableSkill(s)} disabled={desirableSkills.some(x=>x.toLowerCase()===s.toLowerCase())}>{s}</button>
          ))}
        </div>
        <div className="tag-input-row">
          <input
            type="text"
            aria-label={t('vacancyForm.desirableNew')}
            placeholder={t('vacancyForm.desirablePlaceholder')}
            value={desirableInput}
            onChange={(event) => setDesirableInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault()
                addDesirableSkill()
              }
            }}
          />
          <button type="button" className="btn btn--secondary" onClick={() => addDesirableSkill()}>
            {t('vacancyForm.addDesirable')}
          </button>
        </div>

        {desirableSkills.length > 0 ? (
          <ul className="tag-list" aria-label={t('vacancyForm.desirableList')}>
            {desirableSkills.map((req) => (
              <li key={req} className="tag-chip tag-desirable">
                <span>{req}</span>
                <button
                  type="button"
                  aria-label={t('vacancyForm.removeDesirable', { skill: req })}
                  onClick={() => removeDesirableSkill(req)}
                >
                  x
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">{t('vacancyForm.desirableEmpty')}</p>
        )}
      </details>

      <details open className="form-section" data-testid="objective-conditions-section">
        <summary><strong>{t('vacancyForm.section4')}</strong></summary>

        <div className="form-grid">
          <label className="field">
            <span>{t('vacancyForm.workMode')}</span>
            <select
              name="work_mode"
              value={workMode}
              onChange={(event) => setWorkMode(event.target.value as WorkMode)}
            >
              <option value="remote">{t('vacancyForm.workModeOptions.remote')}</option>
              <option value="hybrid">{t('vacancyForm.workModeOptions.hybrid')}</option>
              <option value="onsite">{t('vacancyForm.workModeOptions.onsite')}</option>
            </select>
          </label>

          <label className="field">
            <span>{t('vacancyForm.location')}</span>
            <input
              type="text"
              name="location"
              placeholder={t('vacancyForm.locationPlaceholder')}
              value={location}
              onChange={(event) => setLocation(event.target.value)}
            />
          </label>

          <label className="field">
            <span>{t('vacancyForm.contractType')}</span>
            <select
              name="contract_type"
              value={contractType}
              onChange={(event) => setContractType(event.target.value as ContractType)}
            >
              <option value="full_time">{t('vacancyForm.contractOptions.full_time')}</option>
              <option value="part_time">{t('vacancyForm.contractOptions.part_time')}</option>
              <option value="internship">{t('vacancyForm.contractOptions.internship')}</option>
              <option value="freelance">{t('vacancyForm.contractOptions.freelance')}</option>
            </select>
          </label>

          <label className="field">
            <span>{t('vacancyForm.status')}</span>
            <select
              name="status"
              value={status}
              onChange={(event) => setStatus(event.target.value as VacancyStatus)}
            >
              <option value="open">{t('vacancyForm.statusOptions.open')}</option>
              <option value="draft">{t('vacancyForm.statusOptions.draft')}</option>
              <option value="closed">{t('vacancyForm.statusOptions.closed')}</option>
            </select>
          </label>
        </div>

        <div className="form-grid salary-grid">
          <label className="field">
            <span>{t('vacancyForm.salaryMin')}</span>
            <input
              type="number"
              name="salary_min"
              min="0"
              step="500"
              placeholder="22000"
              value={salaryMin}
              onChange={(event) => setSalaryMin(event.target.value)}
            />
          </label>

          <label className="field">
            <span>{t('vacancyForm.salaryMax')}</span>
            <input
              type="number"
              name="salary_max"
              min="0"
              step="500"
              placeholder="28000"
              value={salaryMax}
              onChange={(event) => setSalaryMax(event.target.value)}
            />
          </label>

          <label className="field">
            <span>{t('vacancyForm.currency')}</span>
            <select
              name="salary_currency"
              value={salaryCurrency}
              onChange={(event) => setSalaryCurrency(event.target.value)}
            >
              <option value="EUR">EUR</option>
              <option value="USD">USD</option>
              <option value="GBP">GBP</option>
            </select>
          </label>
        </div>
      </details>

      {errorMessage && (
        <p role="alert" className="form-error">
          {errorMessage}
        </p>
      )}
      {successMessage && (
        <p role="status" className="form-success">
          {successMessage}
        </p>
      )}

      <div className="form-actions">
        <button type="submit" className="btn btn--primary" disabled={isSubmitting}>
          {isSubmitting ? t('vacancyForm.saving') : t('vacancyForm.save')}
        </button>
      </div>
    </form>
  )
}
