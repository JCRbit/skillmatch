import { useState } from 'react'
import type { FormEvent } from 'react'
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
      setErrorMessage('El título de la vacante debe tener al menos 3 caracteres.')
      return
    }
    if (cleanDescription.length < 15) {
      setErrorMessage('La descripción del puesto debe detallar responsabilidades (mínimo 15 caracteres).')
      return
    }
    if (essentialSkills.length === 0) {
      setErrorMessage('Añade al menos un requisito esencial para poder evaluar el encaje con evidencia.')
      return
    }

    const parsedMin = salaryMin.trim() === '' ? null : Number(salaryMin)
    const parsedMax = salaryMax.trim() === '' ? null : Number(salaryMax)

    if (
      (parsedMin !== null && (!Number.isFinite(parsedMin) || !Number.isInteger(parsedMin))) ||
      (parsedMax !== null && (!Number.isFinite(parsedMax) || !Number.isInteger(parsedMax)))
    ) {
      setErrorMessage('El rango salarial debe contener importes enteros válidos.')
      return
    }
    if (parsedMin !== null && parsedMin < 0) {
      setErrorMessage('El salario mínimo no puede ser negativo.')
      return
    }
    if (parsedMax !== null && parsedMax < 0) {
      setErrorMessage('El salario máximo no puede ser negativo.')
      return
    }
    if (parsedMin !== null && parsedMax !== null && parsedMin > parsedMax) {
      setErrorMessage('El salario mínimo no puede superar al salario máximo.')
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
      setSuccessMessage('Vacante guardada correctamente.')
      setTitle('')
      setDescription('')
      setEssentialSkills([])
      setDesirableSkills([])
      setSalaryMin('')
      setSalaryMax('')
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Error inesperado al guardar la vacante.')
    }
  }

  return (
    <form className="auth-form" onSubmit={handleSubmit} noValidate>
      <div className="field">
        <span>Plantilla rápida (opcional)</span>
        <div className="chip-group" role="group" aria-label="Plantillas rápidas">
          {TEMPLATES.map((t) => (
            <button key={t.id} type="button" className="chip-suggestion" onClick={() => applyTemplate(t.id)}>
              {t.label}
            </button>
          ))}
        </div>
        <p className="muted">La plantilla precarga datos editables; no limita tus requisitos.</p>
      </div>

      <details open className="form-section">
        <summary><strong>1. Definición del puesto y seniority</strong></summary>

        <div className="form-grid">
          <label className="field">
            <span>Título de la vacante *</span>
            <input
              type="text"
              name="title"
              placeholder="Ej. Backend Python Junior"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              required
            />
          </label>

          <label className="field">
            <span>Nivel de seniority *</span>
            <select
              name="seniority"
              value={seniority}
              onChange={(event) => setSeniority(event.target.value as SeniorityLevel)}
            >
              <option value="junior">Junior (0-2 años / portfolio verificable)</option>
              <option value="mid">Mid (2-5 años)</option>
              <option value="senior">Senior (+5 años)</option>
            </select>
          </label>
        </div>

        <label className="field">
          <span>Descripción y propósito del rol *</span>
          <textarea
            name="description"
            rows={4}
            placeholder="Describe el equipo, el impacto esperado y las tareas principales sin sesgos ni requisitos ocultos."
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            required
          />
        </label>
      </details>

      <details open className="form-section" data-testid="essential-requirements-section">
        <summary><strong>2. Requisitos esenciales (imprescindibles)</strong></summary>
        <p className="muted">
          Competencias indispensables para desempeñar el puesto. Se usan como criterios base explicables.
        </p>

        <div className="chip-group" role="group" aria-label="Sugerencias de requisitos esenciales">
          {SUGGESTED_SKILLS.map((s) => {
            const added = essentialSkills.some((x) => x.toLowerCase() === s.toLowerCase())
            return (
              <button
                key={s}
                type="button"
                className={`chip-suggestion${added ? ' chip-suggestion--added' : ''}`}
                onClick={() => addEssentialSkill(s)}
                disabled={added}
              >
                <span aria-hidden="true">{added ? '✓' : '+'}</span>
                {s}
              </button>
            )
          })}
        </div>
        <div className="tag-input-row">
          <input
            type="text"
            aria-label="Nuevo requisito esencial"
            placeholder="Ej. Python 3.11+, SQL básico, Git"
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
            Añadir esencial
          </button>
        </div>

        {essentialSkills.length > 0 ? (
          <ul className="tag-list" aria-label="Lista de requisitos esenciales">
            {essentialSkills.map((req) => (
              <li key={req} className="tag-chip tag-essential">
                <span>{req}</span>
                <button
                  type="button"
                  aria-label={`Eliminar requisito esencial ${req}`}
                  onClick={() => removeEssentialSkill(req)}
                >
                  <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" aria-hidden="true" focusable="false">
                    <path d="M18 6 6 18M6 6l12 12" />
                  </svg>
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">Aún no has añadido requisitos esenciales.</p>
        )}
      </details>

      <details open className="form-section" data-testid="desirable-requirements-section">
        <summary><strong>3. Requisitos deseables (valorables / no excluyentes)</strong></summary>
        <p className="muted">
          Conocimientos complementarios que suman afinidad pero no bloquean candidaturas junior.
        </p>

        <div className="chip-group" role="group" aria-label="Sugerencias de requisitos deseables">
          {SUGGESTED_SKILLS.map((s) => {
            const added = desirableSkills.some((x) => x.toLowerCase() === s.toLowerCase())
            return (
              <button
                key={s}
                type="button"
                className={`chip-suggestion${added ? ' chip-suggestion--added' : ''}`}
                onClick={() => addDesirableSkill(s)}
                disabled={added}
              >
                <span aria-hidden="true">{added ? '✓' : '+'}</span>
                {s}
              </button>
            )
          })}
        </div>
        <div className="tag-input-row">
          <input
            type="text"
            aria-label="Nuevo requisito deseable"
            placeholder="Ej. Docker, pytest, FastAPI"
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
            Añadir deseable
          </button>
        </div>

        {desirableSkills.length > 0 ? (
          <ul className="tag-list" aria-label="Lista de requisitos deseables">
            {desirableSkills.map((req) => (
              <li key={req} className="tag-chip tag-desirable">
                <span>{req}</span>
                <button
                  type="button"
                  aria-label={`Eliminar requisito deseable ${req}`}
                  onClick={() => removeDesirableSkill(req)}
                >
                  <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" aria-hidden="true" focusable="false">
                    <path d="M18 6 6 18M6 6l12 12" />
                  </svg>
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">Sin requisitos deseables añadidos (opcional).</p>
        )}
      </details>

      <details open className="form-section" data-testid="objective-conditions-section">
        <summary><strong>4. Condiciones objetivas de la oferta</strong></summary>

        <div className="form-grid">
          <label className="field">
            <span>Modalidad de trabajo</span>
            <select
              name="work_mode"
              value={workMode}
              onChange={(event) => setWorkMode(event.target.value as WorkMode)}
            >
              <option value="remote">Remoto</option>
              <option value="hybrid">Híbrido</option>
              <option value="onsite">Presencial</option>
            </select>
          </label>

          <label className="field">
            <span>Ubicación</span>
            <input
              type="text"
              name="location"
              placeholder="Ej. Madrid / Remoto España"
              value={location}
              onChange={(event) => setLocation(event.target.value)}
            />
          </label>

          <label className="field">
            <span>Tipo de contrato</span>
            <select
              name="contract_type"
              value={contractType}
              onChange={(event) => setContractType(event.target.value as ContractType)}
            >
              <option value="full_time">Tiempo completo</option>
              <option value="part_time">Tiempo parcial</option>
              <option value="internship">Prácticas / Formación</option>
              <option value="freelance">Freelance / Mercantil</option>
            </select>
          </label>

          <label className="field">
            <span>Estado de publicacion</span>
            <select
              name="status"
              value={status}
              onChange={(event) => setStatus(event.target.value as VacancyStatus)}
            >
              <option value="open">Abierta / Publicada</option>
              <option value="draft">Borrador</option>
              <option value="closed">Cerrada</option>
            </select>
          </label>
        </div>

        <div className="form-grid salary-grid">
          <label className="field">
            <span>Salario mínimo anual bruto</span>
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
            <span>Salario máximo anual bruto</span>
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
            <span>Divisa</span>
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

      <button type="submit" className="btn btn--primary" disabled={isSubmitting}>
        {isSubmitting ? 'Guardando vacante...' : 'Guardar vacante'}
      </button>
    </form>
  )
}
