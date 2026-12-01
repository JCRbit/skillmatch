
import type { Evidence, EvidenceReviewPayload } from '../types/projects'
import { countPending, splitEvidences } from '../utils/evidence'
import { EvidenceCard } from './EvidenceCard'

interface EvidenceReviewListProps {
  evidences: readonly Evidence[]
  /** IDs de las señales que tienen una petición en curso. */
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
  if (evidences.length === 0) {
    return (
      <p className="muted">
        No hemos detectado competencias de nuestra taxonomía en este proyecto. Puedes aportar otro
        proyecto con más detalle en la descripción o el stack.
      </p>
    )
  }

  const { active, withdrawn } = splitEvidences(evidences)
  const pending = countPending(evidences)

  return (
    <>
      <p className="muted" aria-live="polite">
        {pending === 0
          ? 'No tienes señales pendientes de revisar.'
          : `${pending} ${pending === 1 ? 'señal pendiente' : 'señales pendientes'} de revisar.`}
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
          <summary>Retiradas ({withdrawn.length})</summary>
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
