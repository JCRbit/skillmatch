import { useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import {
  evaluateRoleProfileCard,
  fetchCandidateEvidenceSnapshot,
  listReferenceRoleProfiles,
  MAX_COMPARED_ROLE_CARDS,
} from '../api/candidateMatching'
import type { CandidateEvidenceSnapshot, RoleProfileDefinition } from '../types/matching'

interface RoleCardsComparisonProps {
  accessToken?: string | null
  loadProfiles?: () => Promise<RoleProfileDefinition[]>
  loadSnapshot?: (accessToken?: string | null) => Promise<CandidateEvidenceSnapshot>
}

export function RoleCardsComparison({
  accessToken,
  loadProfiles = listReferenceRoleProfiles,
  loadSnapshot = fetchCandidateEvidenceSnapshot,
}: RoleCardsComparisonProps) {
  const { t } = useTranslation('candidate')
  const [profiles, setProfiles] = useState<RoleProfileDefinition[]>([])
  const [snapshot, setSnapshot] = useState<CandidateEvidenceSnapshot>({
    confirmedEvidenceSkills: [],
    evidenceLabelsBySkill: {},
    declaredSkills: [],
  })
  const [selectedRoleIds, setSelectedRoleIds] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectionNotice, setSelectionNotice] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    Promise.all([loadProfiles(), loadSnapshot(accessToken)])
      .then(([loadedProfiles, loadedSnapshot]) => {
        if (!active) return
        setError(null)
        setProfiles(loadedProfiles)
        setSnapshot(loadedSnapshot)
      })
      .catch((err: unknown) => {
        if (!active) return
        setError(
          err instanceof Error
            ? err.message
            : t('roleCards.loadError'),
        )
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [accessToken, loadProfiles, loadSnapshot, t])

  function handleToggleRole(roleId: string, roleName: string) {
    setSelectedRoleIds((current) => {
      if (current.includes(roleId)) {
        setSelectionNotice(`Se quitó "${roleName}" de la comparación activa.`)
        return current.filter((item) => item !== roleId)
      }
      if (current.length >= MAX_COMPARED_ROLE_CARDS) {
        setSelectionNotice(
          `Solo puedes comparar hasta ${MAX_COMPARED_ROLE_CARDS} role cards a la vez. Retira una tarjeta antes de añadir "${roleName}".`,
        )
        return current
      }
      setSelectionNotice(`Se añadió "${roleName}" a la comparación (${current.length + 1}/${MAX_COMPARED_ROLE_CARDS}).`)
      return [...current, roleId]
    })
  }

  const comparedCards = useMemo(() => {
    const profileMap = new Map<string, RoleProfileDefinition>(profiles.map((profile) => [profile.role_id, profile]))
    return selectedRoleIds
      .map((roleId) => profileMap.get(roleId))
      .filter((profile): profile is RoleProfileDefinition => Boolean(profile))
      .map((profile) => evaluateRoleProfileCard(profile, snapshot))
  }, [profiles, selectedRoleIds, snapshot])

  return (
    <section className="role-comparison-section" aria-labelledby="role-cards-comparison-heading">
      <div className="opportunities-header">
        <div>
          <h2 id="role-cards-comparison-heading">{t('roleCards.title')}</h2>
          <p className="muted">{t('roleCards.subtitle')}</p>
        </div>
        <p className="eyebrow" role="status">
          {t('roleCards.selected', { count: selectedRoleIds.length, max: MAX_COMPARED_ROLE_CARDS })}
        </p>
      </div>

      {selectionNotice && (
        <p role="status" className="info-card">
          {selectionNotice}
        </p>
      )}

      {loading && <p className="muted">{t('roleCards.loading')}</p>}

      {!loading && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
        </div>
      )}

      {!loading && !error && profiles.length === 0 && (
        <div className="info-card">
          <p className="muted">{t('roleCards.emptyProfiles')}</p>
        </div>
      )}

      {!loading && !error && profiles.length > 0 && (
        <>
          <div className="role-selector-bar" aria-label={t('roleCards.selectorAria')}>
            {profiles.map((profile) => {
              const isSelected = selectedRoleIds.includes(profile.role_id)
              const isAtLimit = !isSelected && selectedRoleIds.length >= MAX_COMPARED_ROLE_CARDS
              return (
                <button
                  key={profile.role_id}
                  type="button"
                  className={isSelected ? 'btn btn--primary' : 'btn btn--ghost'}
                  aria-pressed={isSelected}
                  aria-disabled={isAtLimit}
                  onClick={() => handleToggleRole(profile.role_id, profile.name)}
                >
                  {isSelected ? t('roleCards.remove', { name: profile.name }) : t('roleCards.add', { name: profile.name })}
                </button>
              )
            })}
          </div>

          {comparedCards.length === 0 ? (
            <div className="info-card">
              <p className="muted">
                {t('roleCards.emptySelection', { max: MAX_COMPARED_ROLE_CARDS })}
              </p>
            </div>
          ) : (
            <div className="role-grid">
              {comparedCards.map((card) => (
                <article key={card.roleId} className="info-card" data-testid={`role-card-${card.roleId}`}>
                  <p className="eyebrow">
                    {t('roleCards.essentialConfirmed', { confirmed: card.essentialConfirmedCount, total: card.essentialTotal })}
                  </p>
                  <h3>{card.name}</h3>
                  <p className="muted">{card.description}</p>

                  <p className="muted">
                    <strong>{t('roleCards.confirmedEvidence')}</strong>{' '}
                    {card.confirmedSkills.length > 0 ? card.confirmedSkills.join(', ') : t('roleCards.noneConfirmed')}
                  </p>
                  <p className="muted">
                    <strong>{t('roleCards.declaredOnly')}</strong>{' '}
                    {card.declaredOnlySkills.length > 0
                      ? card.declaredOnlySkills.join(', ')
                      : t('roleCards.noneDeclared')}
                  </p>
                  <p className="muted">
                    <strong>{t('roleCards.essentialGaps')}</strong>{' '}
                    {card.gapSkills.length > 0 ? card.gapSkills.join(', ') : t('roleCards.noEssentialGaps')}
                  </p>

                  <div>
                    <strong>{t('roleCards.nextSteps')}</strong>
                    <ul>
                      {(() => {
                        const steps = []
                        if (card.declaredOnlySkills.length > 0) steps.push(t('roleCards.stepDeclared', { skills: card.declaredOnlySkills.join(', ') }))
                        if (card.gapSkills.length > 0) steps.push(t('roleCards.stepGaps', { skills: card.gapSkills.join(', ') }))
                        const missingDesirable = card.requirements.filter((item) => item.category === 'desirable' && item.coverageStatus === 'missing_gap').map((item) => item.skill)
                        if (missingDesirable.length > 0 && steps.length < 3) steps.push(t('roleCards.stepDesirable', { skills: missingDesirable.slice(0, 3).join(', ') }))
                        if (steps.length === 0) steps.push(t('roleCards.stepKeepUpdated', { name: card.name }))
                        return steps.slice(0, 3).map((step) => <li key={step}>{step}</li>)
                      })()}
                    </ul>
                  </div>

                  <div className="hero-actions">
                    <button
                      type="button"
                      className="btn btn--ghost"
                      onClick={() => handleToggleRole(card.roleId, card.name)}
                    >
                      Quitar de comparación
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  )
}
