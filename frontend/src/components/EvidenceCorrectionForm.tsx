import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import type { FormEvent } from 'react'
import { SKILL_TAXONOMY } from '../data/skillTaxonomy'
import type { Evidence, EvidenceReviewPayload } from '../types/projects'
import { EVIDENCE_LIMITS } from '../types/projects'
import { buildCorrectionPayload } from '../utils/evidence'

interface EvidenceCorrectionFormProps {
  evidence: Evidence
  busy: boolean
  /** Devuelve `true` si el servidor aceptó la corrección. */
  onSubmit: (payload: EvidenceReviewPayload) => Promise<boolean>
  onCancel: () => void
}

function groupByCategory() {
  const groups = new Map<string, { canonicalId: string; label: string }[]>()
  for (const skill of SKILL_TAXONOMY) {
    const list = groups.get(skill.category) ?? []
    list.push(skill)
    groups.set(skill.category, list)
  }
  return [...groups.entries()]
}

export function EvidenceCorrectionForm({
  evidence,
  busy,
  onSubmit,
  onCancel,
}: EvidenceCorrectionFormProps) {
  const { t } = useTranslation('candidate')
  const [canonicalId, setCanonicalId] = useState(evidence.canonical_id)
  const [matchedTerm, setMatchedTerm] = useState(evidence.matched_term)
  const [note, setNote] = useState(evidence.note ?? '')
  const [error, setError] = useState<string | null>(null)

  const idPrefix = `evidence-${evidence.id}`
  const knownSkill = SKILL_TAXONOMY.some((s) => s.canonicalId === evidence.canonical_id)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const result = buildCorrectionPayload(evidence, { canonicalId, matchedTerm, note })
    if (result.ok === false) {
      setError(result.error)
      return
    }
    setError(null)
    await onSubmit(result.payload)
  }

  return (
    <form className="evidence-correction" onSubmit={handleSubmit} noValidate>
      <label className="field" htmlFor={`${idPrefix}-skill`}>
        {t('evidenceCorrection.correctSkill')}
        <select
          id={`${idPrefix}-skill`}
          value={canonicalId}
          onChange={(event) => setCanonicalId(event.target.value)}
          disabled={busy}
        >
          {!knownSkill && <option value={evidence.canonical_id}>{evidence.skill_label}</option>}
          {groupByCategory().map(([category, skills]) => (
            <optgroup key={category} label={category}>
              {skills.map((skill) => (
                <option key={skill.canonicalId} value={skill.canonicalId}>
                  {skill.label}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
      </label>

      <label className="field" htmlFor={`${idPrefix}-term`}>
        {t('evidenceCorrection.detectedTerm')}
        <input
          id={`${idPrefix}-term`}
          type="text"
          value={matchedTerm}
          maxLength={EVIDENCE_LIMITS.matchedTerm}
          onChange={(event) => setMatchedTerm(event.target.value)}
          disabled={busy}
        />
      </label>

      <label className="field" htmlFor={`${idPrefix}-note`}>
        {t('evidenceCorrection.note')}
        <textarea
          id={`${idPrefix}-note`}
          rows={2}
          value={note}
          maxLength={EVIDENCE_LIMITS.note}
          onChange={(event) => setNote(event.target.value)}
          disabled={busy}
        />
      </label>

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}

      <div className="evidence-actions">
        <button type="submit" className="btn btn--primary" disabled={busy}>
          {t('evidenceCorrection.save')}
        </button>
        <button type="button" className="btn btn--ghost" onClick={onCancel} disabled={busy}>
          Cancelar
        </button>
      </div>
    </form>
  )
}
