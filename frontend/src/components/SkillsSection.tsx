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
    <section aria-labelledby="skills-heading">
      <h2 id="skills-heading">Mis skills</h2>

      <p className="muted">
        Añade las tecnologías y competencias que declaras conocer.
        El nivel es una autodeclaración, no una evaluación automática.
      </p>

      {isLoadingSkills && <p role="status">Cargando skills...</p>}

      {!isLoadingSkills && skills.length === 0 && (
        <p>Aún no has añadido ninguna skill.</p>
      )}

      {skills.length > 0 && (
        <ul>
          {skills.map((skill) => (
            <li key={skill.id}>
              <strong>{skill.name}</strong>
              {' — '}
              {skill.level === 'beginner'
                ? 'Principiante'
                : skill.level === 'intermediate'
                  ? 'Intermedio'
                  : 'Avanzado'}

              <button
                type="button"
                className="btn"
                onClick={() => onEditSkill(skill)}
                disabled={isSavingSkill || deletingSkillId !== null}
              >
                Editar
              </button>

              <button
                type="button"
                className="btn"
                onClick={() => onDeleteSkill(skill.id)}
                disabled={isSavingSkill || deletingSkillId !== null}
              >
                {deletingSkillId === skill.id ? 'Eliminando...' : 'Eliminar'}
              </button>
            </li>
          ))}
        </ul>
      )}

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
    </section>
  )
}
