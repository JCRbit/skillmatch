import { useTranslation } from 'react-i18next'
import type { Evidence, EvidenceReviewPayload } from '../types/projects'
import { countPending, splitEvidences } from '../utils/evidence'
import { EvidenceCard } from './EvidenceCard'

interface EvidenceReviewListProps {
  evidences: readonly Evidence[]
  pendingIds: ReadonlySet<number>
  onReview: (evidence: Evidence, payload: EvidenceReviewPayload) => Promise<boolean>
  accessToken?: string
  projectId?: number
  onUnauthorized?: () => void
}

export function EvidenceReviewList({
  evidences,
  pendingIds,
  onReview,
  accessToken,
  projectId,
  onUnauthorized,
}: EvidenceReviewListProps) {
  const { t } = useTranslation('candidate')
  if (evidences.length === 0) {
    return <p className="muted">{t('evidenceList.empty')}</p>
  }

  const { active, withdrawn } = splitEvidences(evidences)
  const pending = countPending(evidences)

  return (
    <>
      <p className="muted" aria-live="polite">
        {pending === 0
          ? t('evidenceList.nonePending')
          : pending === 1
            ? t('evidenceList.pendingOne', { count: pending })
            : t('evidenceList.pendingMany', { count: pending })}
      </p>

      {active.length > 0 && (
        <ul className="evidence-list">
          {active.map((evidence) => (
            <EvidenceCard
              key={evidence.id}
              evidence={evidence}
              busy={pendingIds.has(evidence.id)}
              onReview={onReview}
              accessToken={accessToken}
              projectId={projectId}
              onUnauthorized={onUnauthorized}
            />
          ))}
        </ul>
      )}

      {withdrawn.length > 0 && (
        <details className="evidence-withdrawn">
          <summary>{t('evidenceList.withdrawn', { count: withdrawn.length })}</summary>
          <ul className="evidence-list">
            {withdrawn.map((evidence) => (
              <EvidenceCard
                key={evidence.id}
                evidence={evidence}
                busy={pendingIds.has(evidence.id)}
                onReview={onReview}
                accessToken={accessToken}
                projectId={projectId}
                onUnauthorized={onUnauthorized}
              />
            ))}
          </ul>
        </details>
      )}
    </>
  )
}
