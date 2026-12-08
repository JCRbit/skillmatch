import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { buildMergedStatusItems, filterStatusItems } from '../api/companyMatchStatus'
import type { CompanyInterestStatus, CompanyRequestStatusItem } from '../types/companyMatchStatus'

interface CompanyMatchStatusPanelProps {
  items?: CompanyRequestStatusItem[]
  interestedCandidateIds?: number[]
  onWithdraw?: (candidateId: number) => void
}

export function CompanyMatchStatusPanel({
  items = [],
  interestedCandidateIds = [],
  onWithdraw,
}: CompanyMatchStatusPanelProps) {
  const { t } = useTranslation('company')
  const [filterStatus, setFilterStatus] = useState<'all' | CompanyInterestStatus>('all')
  const mergedItems = useMemo(() => buildMergedStatusItems(items, interestedCandidateIds), [items, interestedCandidateIds])
  const visibleItems = useMemo(() => filterStatusItems(mergedItems, filterStatus), [mergedItems, filterStatus])

  const statusLabel = (status: CompanyInterestStatus) => t(`companyMatchStatus.statusLabels.${status}`)

  const displayRoleTrack = (entry: CompanyRequestStatusItem) => {
    const m = /^Perfil seudonimizado #(\d+)$/.exec(entry.roleTrack)
    return m ? t('companyMatchStatus.candidateProfile', { id: m[1] }) : entry.roleTrack
  }
  const displayUpdatedAt = (value: string) =>
    value === 'Sesión actual' ? t('companyMatchStatus.currentSession') : value
  const displayNote = (value?: string) => {
    if (!value) return value
    return value === 'Sin decisión automática; seguimiento manual bajo blind hiring.'
      ? t('companyMatchStatus.defaultNote')
      : value
  }

  return (
    <section aria-label={t('companyMatchStatus.aria')}>
      <h2>{t('companyMatchStatus.title')}</h2>
      <p className="muted">{t('companyMatchStatus.subtitle')}</p>
      <div className="hero-actions">
        <button type="button" className={filterStatus === 'all' ? 'btn btn--primary' : 'btn btn--ghost'} onClick={() => setFilterStatus('all')}>
          {t('companyMatchStatus.all', { count: mergedItems.length })}
        </button>
        <button type="button" className={filterStatus === 'expressed' ? 'btn btn--primary' : 'btn btn--ghost'} onClick={() => setFilterStatus('expressed')}>
          {t('companyMatchStatus.expressed')}
        </button>
        <button type="button" className={filterStatus === 'pending_review' ? 'btn btn--primary' : 'btn btn--ghost'} onClick={() => setFilterStatus('pending_review')}>
          {t('companyMatchStatus.pendingReview')}
        </button>
        <button type="button" className={filterStatus === 'withdrawn' ? 'btn btn--primary' : 'btn btn--ghost'} onClick={() => setFilterStatus('withdrawn')}>
          {t('companyMatchStatus.withdrawn')}
        </button>
      </div>
      {visibleItems.length === 0 ? (
        <div className="info-card">
          <p className="muted">{t('companyMatchStatus.empty')}</p>
        </div>
      ) : (
        <div className="role-grid">
          {visibleItems.map((entry) => (
            <article key={entry.id} className="info-card">
              <p className="eyebrow">{t('companyMatchStatus.candidate', { id: entry.candidateId })} · {displayUpdatedAt(entry.updatedAt)}</p>
              <h3>{displayRoleTrack(entry)}</h3>
              {entry.vacancyTitle && <p className="muted"><strong>{t('companyMatchStatus.vacancy')}</strong> {entry.vacancyTitle}</p>}
              <p className="muted"><strong>{t('companyMatchStatus.status')}</strong> {statusLabel(entry.status)}</p>
              {entry.note && <p className="muted">{displayNote(entry.note)}</p>}
              {onWithdraw && entry.status !== 'withdrawn' && (
                <div className="hero-actions">
                  <button type="button" className="btn btn--secondary" onClick={() => onWithdraw(entry.candidateId)}>
                    {t('companyMatchStatus.withdraw')}
                  </button>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  )
}
