import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import type { Evidence, EvidenceReviewPayload } from '../types/projects'
import {
  availableActions,
  CONFIRM_PAYLOAD,
  EVIDENCE_STATUS_LABELS,
  evidenceSourceLabel,
  WITHDRAW_PAYLOAD,
} from '../utils/evidence'
import { EvidenceCorrectionForm } from './EvidenceCorrectionForm'
import { EvidenceAuditTrail } from './EvidenceAuditTrail'

interface EvidenceCardProps {
  evidence: Evidence
  /** Hay una petición en curso para esta señal: se bloquean sus acciones. */
  busy: boolean
  /** Devuelve `true` si el servidor aceptó la revisión. */
  onReview: (evidence: Evidence, payload: EvidenceReviewPayload) => Promise<boolean>
  accessToken?: string
  projectId?: number
  onUnauthorized?: () => void
}

export function EvidenceCard({
  evidence,
  busy,
  onReview,
  accessToken,
  projectId,
  onUnauthorized,
}: EvidenceCardProps) {
  const { t } = useTranslation('candidate')
  const [correcting, setCorrecting] = useState(false)
  const actions = availableActions(evidence.status)
  const restoring = evidence.status === 'withdrawn'

  async function submitCorrection(payload: EvidenceReviewPayload): Promise<boolean> {
    const accepted = await onReview(evidence, payload)
    if (accepted) setCorrecting(false)
    return accepted
  }

  return (
    <li className={`evidence-card evidence-card--${evidence.status}`}>
      <div className="evidence-card__header">
        <strong>{evidence.skill_label}</strong>
        <span className={`status-badge status-badge--${evidence.status}`}>
          {EVIDENCE_STATUS_LABELS[evidence.status]}
        </span>
      </div>

      <p className="muted evidence-card__meta">
        Detectada en {evidenceSourceLabel(evidence.source)} a partir de «{evidence.matched_term}».
      </p>

      {evidence.note && <p className="evidence-card__note">{t('evidenceCard.note', { note: evidence.note })}</p>}

      {correcting ? (
        <EvidenceCorrectionForm
          evidence={evidence}
          busy={busy}
          onSubmit={submitCorrection}
          onCancel={() => setCorrecting(false)}
        />
      ) : (
        <div className="evidence-actions">
          {actions.includes('confirm') && (
            <button
              type="button"
              className="btn btn--primary"
              disabled={busy}
              aria-label={`${restoring ? t('evidenceCard.restore') : t('evidenceCard.confirm')} ${evidence.skill_label}`}
              onClick={() => void onReview(evidence, CONFIRM_PAYLOAD)}
            >
              {restoring ? t('evidenceCard.restore') : t('evidenceCard.confirm')}
            </button>
          )}
          {actions.includes('correct') && (
            <button
              type="button"
              className="btn btn--secondary"
              disabled={busy}
              aria-label={`${t('evidenceCard.correct')} ${evidence.skill_label}`}
              onClick={() => setCorrecting(true)}
            >
              Corregir
            </button>
          )}
          {actions.includes('withdraw') && (
            <button
              type="button"
              className="btn btn--ghost"
              disabled={busy}
              aria-label={`${t('evidenceCard.withdraw')} ${evidence.skill_label}`}
              onClick={() => void onReview(evidence, WITHDRAW_PAYLOAD)}
            >
              Retirar
            </button>
          )}
        </div>
      )}

      {accessToken !== undefined &&
        projectId !== undefined &&
        onUnauthorized !== undefined && (
          <EvidenceAuditTrail
            key={`${evidence.id}-${evidence.updated_at}`}
            accessToken={accessToken}
            projectId={projectId}
            evidenceId={evidence.id}
            onUnauthorized={onUnauthorized}
          />
        )}
    </li>
  )
}
