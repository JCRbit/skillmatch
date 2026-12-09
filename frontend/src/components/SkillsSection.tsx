import { useState, type FormEvent } from 'react'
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
  const [openMenuId, setOpenMenuId] = useState<number | null>(null)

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
                        <span className={`skill-card__level skill-card__level--${skill.level}`}>
                          {group.label}
                        </span>
                      </div>

                      <details
                        className="skill-card__actions"
                        open={openMenuId === skill.id}
                        onToggle={(event) => {
                          if (event.currentTarget.open) {
                            setOpenMenuId(skill.id)
                          } else if (openMenuId === skill.id) {
                            setOpenMenuId(null)
                          }
                        }}
                      >
                        <summary aria-label={`Acciones para ${skill.name}`}>
                          <span aria-hidden="true">⋯</span>
                        </summary>

                        <div className="skill-card__menu">
                          <button
                            type="button"
                            className="btn btn--ghost"
                            onClick={() => {
                              onEditSkill(skill)
                              setOpenMenuId(null)
                            }}
                            disabled={isSavingSkill || deletingSkillId !== null}
                          >
                            Editar
                          </button>

                          <button
                            type="button"
                            className="btn btn--ghost"
                            onClick={() => {
                              onDeleteSkill(skill.id)
                              setOpenMenuId(null)
                            }}
                            disabled={isSavingSkill || deletingSkillId !== null}
                          >
                            {deletingSkillId === skill.id
                              ? 'Eliminando...'
                              : 'Eliminar'}
                          </button>
                        </div>
                      </details>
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
            <div className="hero-actions" aria-label="Sugerencias de skills">
              {['Python', 'SQL', 'Git', 'JavaScript', 'HTML/CSS', 'FastAPI', 'Docker', 'Testing'].map(
                (suggestion) => {
                  const alreadyAdded = skills.some(
                    (s) => s.name.toLowerCase() === suggestion.toLowerCase(),
                  )

                  return (
                    <button
                      key={suggestion}
                      type="button"
                      className={alreadyAdded ? 'btn btn--ghost' : 'btn btn--secondary'}
                      onClick={() => onSkillNameChange(suggestion)}
                      disabled={alreadyAdded || isSavingSkill}
                      aria-pressed={skillName.toLowerCase() === suggestion.toLowerCase()}
                    >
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

          {editingSkillId !== null && (
            <button
              className="btn"
              type="button"
              onClick={onCancelSkillEdit}
              disabled={isSavingSkill}
            >
              Cancelar edición
            </button>
          )}
        </form>
      </div>
    </section>
  )
}
