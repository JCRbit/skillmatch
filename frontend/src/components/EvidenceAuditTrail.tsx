import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { isUnauthorized } from '../api/http'
import { listEvidenceAudit } from '../api/projects'
import type { EvidenceAuditEntry, EvidenceStatus } from '../types/projects'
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

function statusLabel(status: EvidenceStatus): string {
  return EVIDENCE_STATUS_LABELS[status] ?? status
}

export function EvidenceAuditTrail({
  accessToken,
  projectId,
  evidenceId,
  onUnauthorized,
}: EvidenceAuditTrailProps) {
  const { t, i18n } = useTranslation(['candidate', 'common'])
  const [state, setState] = useState<AuditState>({ status: 'idle' })

  const actionLabels: Record<EvidenceAuditEntry['action'], string> = {
    confirm: t('candidate:evidenceAudit.actions.confirm'),
    correct: t('candidate:evidenceAudit.actions.correct'),
    withdraw: t('candidate:evidenceAudit.actions.withdraw'),
  }

  function describeChanges(entry: EvidenceAuditEntry): string[] {
    const changes: string[] = []
    const fields = [
      ['canonical_id', t('candidate:evidenceAudit.fields.canonical_id')],
      ['skill_label', t('candidate:evidenceAudit.fields.skill_label')],
      ['matched_term', t('candidate:evidenceAudit.fields.matched_term')],
    ] as const

    for (const [field, label] of fields) {
      const before = entry.before[field]
      const after = entry.after[field]
      if (before !== after && after !== undefined) {
        changes.push(`${label}: ${String(before ?? '—')} → ${String(after ?? '—')}`)
      }
    }

    if (entry.before.note_present !== entry.after.note_present) {
      changes.push(entry.after.note_present === true ? t('candidate:evidenceAudit.noteAdded') : t('candidate:evidenceAudit.noteRemoved'))
    }

    if (changes.length === 0 && entry.action === 'correct') {
      changes.push(t('candidate:evidenceAudit.savedCorrection'))
    }

    return changes
  }

  async function loadAudit() {
    setState({ status: 'loading' })
    try {
      const entries = await listEvidenceAudit(accessToken, projectId, evidenceId)
      setState({ status: 'ready', entries })
    } catch (error) {
      if (isUnauthorized(error)) {
        onUnauthorized()
      } else {
        setState({ status: 'error', message: error instanceof Error ? error.message : t('candidate:evidenceAudit.loadError') })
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
      <summary>{t('candidate:evidenceAudit.title')}</summary>

      {state.status === 'loading' && <p role="status">{t('candidate:evidenceAudit.loading')}</p>}

      {state.status === 'error' && (
        <div>
          <p className="form-error" role="alert">{state.message}</p>
          <button type="button" className="btn btn--secondary" onClick={() => void loadAudit()}>
            {t('common:retry')}
          </button>
        </div>
      )}

      {state.status === 'ready' && (
        state.entries.length === 0 ? (
          <p className="muted">{t('candidate:evidenceAudit.empty')}</p>
        ) : (
          <ol className="evidence-audit__list">
            {state.entries.map((entry, index) => (
              <li key={`${entry.created_at}-${index}`} className="evidence-audit__entry">
                <strong>{actionLabels[entry.action] ?? entry.action}</strong>
                <time dateTime={entry.created_at}>
                  {new Date(entry.created_at).toLocaleString(i18n.language === 'en' ? 'en-US' : 'es-ES')}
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
