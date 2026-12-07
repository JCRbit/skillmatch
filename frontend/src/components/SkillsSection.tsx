import type { FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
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
  const { t } = useTranslation('candidate')

  function levelLabel(level: CandidateSkill['level']) {
    if (level === 'beginner') return t('skills.level.beginner')
    if (level === 'intermediate') return t('skills.level.intermediate')
    return t('skills.level.advanced')
  }

  return (
    <section aria-labelledby="skills-heading">
      <h2 id="skills-heading">{t('skills.title')}</h2>

      <p className="muted">{t('skills.description')}</p>

      {isLoadingSkills && <p role="status">{t('skills.loading')}</p>}

      {!isLoadingSkills && skills.length === 0 && <p>{t('skills.empty')}</p>}

      {skills.length > 0 && (
        <ul>
          {skills.map((skill) => (
            <li key={skill.id}>
              <strong>{skill.name}</strong>
              {' — '}
              {levelLabel(skill.level)}

              <button
                type="button"
                className="btn"
                onClick={() => onEditSkill(skill)}
                disabled={isSavingSkill || deletingSkillId !== null}
              >
                {t('skills.edit')}
              </button>

              <button
                type="button"
                className="btn"
                onClick={() => onDeleteSkill(skill.id)}
                disabled={isSavingSkill || deletingSkillId !== null}
              >
                {deletingSkillId === skill.id ? t('skills.deleting') : t('skills.delete')}
              </button>
            </li>
          ))}
        </ul>
      )}

      <h3>{editingSkillId !== null ? t('skills.editTitle') : t('skills.addTitle')}</h3>

      {editingSkillId === null && (
        <div className="field">
          <span className="muted">{t('skills.quickSuggestions')}</span>
          <div className="hero-actions" aria-label={t('skills.suggestionsAria')}>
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
          {t('skills.nameLabel')}
          <input
            type="text"
            value={skillName}
            onChange={(event) => onSkillNameChange(event.target.value)}
            maxLength={100}
            required
            placeholder={t('skills.namePlaceholder')}
          />
        </label>

        <label className="field">
          {t('skills.levelLabel')}
          <select
            value={skillLevel}
            onChange={(event) =>
              onSkillLevelChange(event.target.value as CandidateSkill['level'])
            }
          >
            <option value="beginner">{t('skills.level.beginner')}</option>
            <option value="intermediate">{t('skills.level.intermediate')}</option>
            <option value="advanced">{t('skills.level.advanced')}</option>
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
            ? t('skills.saving')
            : editingSkillId !== null
              ? t('skills.save')
              : t('skills.add')}
        </button>

        {editingSkillId !== null && (
          <button
            className="btn"
            type="button"
            onClick={onCancelSkillEdit}
            disabled={isSavingSkill}
          >
            {t('skills.cancelEdit')}
          </button>
        )}
      </form>
    </section>
  )
}
