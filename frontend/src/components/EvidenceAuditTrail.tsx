import { useState } from 'react'
import { isUnauthorized } from '../api/http'
import { listEvidenceAudit } from '../api/projects'
import type {
  EvidenceAuditEntry,
  EvidenceStatus,
} from '../types/projects'
import { EVIDENCE_STATUS_LABELS } from '../utils/evidence'

interface EvidenceAuditTrailProps {
  accessToken: string
  projectId: number
  evidenceId: number
  onUnauthorized: () => void
}

type AuditState =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'ready'; entries: EvidenceAuditEntry[] }

const ACTION_LABELS: Record<EvidenceAuditEntry['action'], string> = {
  confirm: 'Confirmación',
  correct: 'Corrección',
  withdraw: 'Retirada',
}

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : 'No se pudo cargar el historial.'
}

function statusLabel(status: EvidenceStatus): string {
  return EVIDENCE_STATUS_LABELS[status] ?? status
}

function describeChanges(entry: EvidenceAuditEntry): string[] {
  const changes: string[] = []
  const fields = [
    ['canonical_id', 'Identificador de competencia'],
    ['skill_label', 'Competencia'],
    ['matched_term', 'Término detectado'],
  ] as const

  for (const [field, label] of fields) {
    const before = entry.before[field]
    const after = entry.after[field]
    if (before !== after && after !== undefined) {
      changes.push(`${label}: ${String(before ?? '—')} → ${String(after ?? '—')}`)
    }
  }

  if (entry.before.note_present !== entry.after.note_present) {
    changes.push(
      entry.after.note_present === true ? 'Se añadió una nota' : 'Se eliminó la nota',
    )
  }

  if (changes.length === 0 && entry.action === 'correct') {
    changes.push('Se guardó una corrección')
  }

  return changes
}

export function EvidenceAuditTrail({
  accessToken,
  projectId,
  evidenceId,
  onUnauthorized,
}: EvidenceAuditTrailProps) {
  const [state, setState] = useState<AuditState>({ status: 'idle' })

  async function loadAudit() {
    setState({ status: 'loading' })
    try {
      const entries = await listEvidenceAudit(accessToken, projectId, evidenceId)
      setState({ status: 'ready', entries })
    } catch (error) {
      if (isUnauthorized(error)) {
        onUnauthorized()
      } else {
        setState({ status: 'error', message: messageOf(error) })
      }
    }
  }

  return (
    <details
      className="evidence-audit"
      onToggle={(event) => {
        if (event.currentTarget.open && state.status === 'idle') {
          void loadAudit()
        }
      }}
    >
      <summary>Historial de revisiones</summary>

      {state.status === 'loading' && <p role="status">Cargando historial…</p>}

      {state.status === 'error' && (
        <div>
          <p className="form-error" role="alert">{state.message}</p>
          <button type="button" className="btn btn--secondary" onClick={() => void loadAudit()}>
            Reintentar
          </button>
        </div>
      )}

      {state.status === 'ready' && (
        state.entries.length === 0 ? (
          <p className="muted">Todavía no hay revisiones registradas.</p>
        ) : (
          <ol className="evidence-audit__list">
            {state.entries.map((entry, index) => (
              <li key={`${entry.created_at}-${index}`} className="evidence-audit__entry">
                <strong>{ACTION_LABELS[entry.action] ?? entry.action}</strong>
                <time dateTime={entry.created_at}>
                  {new Date(entry.created_at).toLocaleString('es-ES')}
                </time>
                <p className="muted">
                  {statusLabel(entry.from_status)} → {statusLabel(entry.to_status)}
                </p>
                {describeChanges(entry).length > 0 && (
                  <ul>
                    {describeChanges(entry).map((change) => <li key={change}>{change}</li>)}
                  </ul>
                )}
              </li>
            ))}
          </ol>
        )
      )}
    </details>
  )
}
