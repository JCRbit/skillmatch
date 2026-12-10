import type { FormEvent } from 'react'
import type { CandidateSkill } from '../api/candidates'

interface SkillsSectionProps {
  skills: CandidateSkill[]
  isLoadingSkills: boolean
  skillName: string
  skillLevel: CandidateSkill['level']
  editingSkillId: number | null
  isSavingSkill: boolean
  deletingSkillId: number | null
  skillError: string | null
  skillSuccess: string | null
  onSkillNameChange: (value: string) => void
  onSkillLevelChange: (value: CandidateSkill['level']) => void
  onEditSkill: (skill: CandidateSkill) => void
  onDeleteSkill: (skillId: number) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
  onCancelSkillEdit: () => void
}

const skillGroups: {
  level: CandidateSkill['level']
  label: string
}[] = [
  { level: 'advanced', label: 'Avanzado' },
  { level: 'intermediate', label: 'Intermedio' },
  { level: 'beginner', label: 'Principiante' },
]

export function SkillsSection({
  skills,
  isLoadingSkills,
  skillName,
  skillLevel,
  editingSkillId,
  isSavingSkill,
  deletingSkillId,
  skillError,
  skillSuccess,
  onSkillNameChange,
  onSkillLevelChange,
  onEditSkill,
  onDeleteSkill,
  onSubmit,
  onCancelSkillEdit,
}: SkillsSectionProps) {
  return (
    <section className="skills-section" aria-labelledby="skills-heading">
      <div className="skills-section__header">
        <div>
          <h2 id="skills-heading">Mis skills</h2>
          <p className="muted">
            Tecnologías y competencias que declaras conocer.
            El nivel es una autodeclaración, no una evaluación automática.
          </p>
        </div>
      </div>

      {isLoadingSkills && <p role="status">Cargando skills...</p>}

      {!isLoadingSkills && skills.length === 0 && (
        <p>Aún no has añadido ninguna skill.</p>
      )}

      {skills.length > 0 && (
        <div className="skills-section__groups">
          {skillGroups.map((group) => {
            const groupSkills = skills
              .filter((skill) => skill.level === group.level)
              .sort((a, b) => a.name.localeCompare(b.name, 'es'))

            if (groupSkills.length === 0) return null

            return (
              <div className="skills-group" key={group.level}>
                <div className="skills-group__header">
                  <h3>{group.label}</h3>
                  <span className="skills-group__count">
                    {groupSkills.length}
                  </span>
                </div>

                <ul className="skills-grid">
                  {groupSkills.map((skill) => (
                    <li className="skill-card" key={skill.id}>
                      <div className="skill-card__content">
                        <strong>{skill.name}</strong>
                      </div>

                      <div
                        className="skill-card__actions"
                        role="group"
                        aria-label={`Acciones para ${skill.name}`}
                      >
                        <button
                          type="button"
                          className="icon-btn"
                          aria-label={`Editar ${skill.name}`}
                          title={`Editar ${skill.name}`}
                          onClick={() => onEditSkill(skill)}
                          disabled={isSavingSkill || deletingSkillId !== null}
                        >
                          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
                            <path d="M12 20h9" />
                            <path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z" />
                          </svg>
                        </button>

                        <button
                          type="button"
                          className="icon-btn icon-btn--danger"
                          aria-label={deletingSkillId === skill.id ? `Eliminando ${skill.name}...` : `Eliminar ${skill.name}`}
                          title={`Eliminar ${skill.name}`}
                          onClick={() => onDeleteSkill(skill.id)}
                          disabled={isSavingSkill || deletingSkillId !== null}
                        >
                          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
                            <path d="M3 6h18" />
                            <path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2" />
                            <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
                            <path d="M10 11v6" />
                            <path d="M14 11v6" />
                          </svg>
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            )
          })}
        </div>
      )}

      <div className="skills-section__form">
        <h3>{editingSkillId !== null ? 'Editar skill' : 'Añadir skill'}</h3>

        {editingSkillId === null && (
          <div className="field">
            <span className="muted">Sugerencias rápidas</span>
            <div className="chip-group" role="group" aria-label="Sugerencias de skills">
              {['Python', 'SQL', 'Git', 'JavaScript', 'HTML/CSS', 'FastAPI', 'Docker', 'Testing'].map(
                (suggestion) => {
                  const alreadyAdded = skills.some(
                    (s) => s.name.toLowerCase() === suggestion.toLowerCase(),
                  )

                  return (
                    <button
                      key={suggestion}
                      type="button"
                      className={`chip-suggestion${alreadyAdded ? ' chip-suggestion--added' : ''}`}
                      onClick={() => onSkillNameChange(suggestion)}
                      disabled={alreadyAdded || isSavingSkill}
                      aria-pressed={skillName.toLowerCase() === suggestion.toLowerCase()}
                    >
                      <span aria-hidden="true">{alreadyAdded ? '✓' : '+'}</span>
                      {suggestion}
                    </button>
                  )
                },
              )}
            </div>
          </div>
        )}

        <form className="auth-form" onSubmit={onSubmit}>
          <label className="field">
            Nombre de la skill
            <input
              type="text"
              value={skillName}
              onChange={(event) => onSkillNameChange(event.target.value)}
              maxLength={100}
              required
              placeholder="Ej. Python"
            />
          </label>

          <label className="field">
            Nivel declarado
            <select
              value={skillLevel}
              onChange={(event) =>
                onSkillLevelChange(event.target.value as CandidateSkill['level'])
              }
            >
              <option value="beginner">Principiante</option>
              <option value="intermediate">Intermedio</option>
              <option value="advanced">Avanzado</option>
            </select>
          </label>

          {skillError && <p className="form-error" role="alert">{skillError}</p>}
          {skillSuccess && <p role="status">{skillSuccess}</p>}

          <div className="form-actions">
            {editingSkillId !== null && (
              <button
                className="btn btn--ghost"
                type="button"
                onClick={onCancelSkillEdit}
                disabled={isSavingSkill}
              >
                Cancelar edición
              </button>
            )}

            <button
              className="btn btn--primary"
              type="submit"
              disabled={isSavingSkill || deletingSkillId !== null}
            >
              {isSavingSkill
                ? 'Guardando...'
                : editingSkillId !== null
                  ? 'Guardar skill'
                  : 'Añadir skill'}
            </button>
          </div>
        </form>
      </div>
    </section>
  )
}
