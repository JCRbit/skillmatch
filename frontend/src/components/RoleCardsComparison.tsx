import { useEffect, useMemo, useState } from 'react'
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
            : 'No se pudieron cargar los perfiles de rol para comparar.',
        )
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [accessToken, loadProfiles, loadSnapshot])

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
          <h2 id="role-cards-comparison-heading">Comparación de role cards (hasta 3)</h2>
          <p className="muted">
            Compara perfiles de referencia de rol (Backend, Frontend y QA Automation) distinguiendo
            competencias con evidencia confirmada frente a competencias solo declaradas y brechas.
            Esta vista es orientativa y no calcula puntuaciones opacas ni decisiones automáticas.
          </p>
        </div>
        <p className="eyebrow" role="status">
          Seleccionadas: {selectedRoleIds.length}/{MAX_COMPARED_ROLE_CARDS}
        </p>
      </div>

      {selectionNotice && (
        <p role="status" className="info-card">
          {selectionNotice}
        </p>
      )}

      {loading && <p className="muted">Cargando perfiles de rol y evidencias…</p>}

      {!loading && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
        </div>
      )}

      {!loading && !error && profiles.length === 0 && (
        <div className="info-card">
          <p className="muted">No hay perfiles de rol disponibles para comparar.</p>
        </div>
      )}

      {!loading && !error && profiles.length > 0 && (
        <>
          <div className="role-selector-bar" aria-label="Selector de perfiles de rol">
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
                  {isSelected ? `Quitar: ${profile.name}` : `Añadir: ${profile.name}`}
                </button>
              )
            })}
          </div>

          {comparedCards.length === 0 ? (
            <div className="info-card">
              <p className="muted">
                Selecciona entre 1 y {MAX_COMPARED_ROLE_CARDS} perfiles de rol para ver su cobertura
                por evidencia confirmada, competencias declaradas y brechas.
              </p>
            </div>
          ) : (
            <div className="role-grid">
              {comparedCards.map((card) => (
                <article key={card.roleId} className="info-card" data-testid={`role-card-${card.roleId}`}>
                  <p className="eyebrow">
                    Esenciales con evidencia confirmada: {card.essentialConfirmedCount}/{card.essentialTotal}
                  </p>
                  <h3>{card.name}</h3>
                  <p className="muted">{card.description}</p>

                  <p className="muted">
                    <strong>Evidencia confirmada:</strong>{' '}
                    {card.confirmedSkills.length > 0 ? card.confirmedSkills.join(', ') : 'Ninguna confirmada'}
                  </p>
                  <p className="muted">
                    <strong>Solo declaradas (sin evidencia confirmada):</strong>{' '}
                    {card.declaredOnlySkills.length > 0
                      ? card.declaredOnlySkills.join(', ')
                      : 'Ninguna declarada adicional'}
                  </p>
                  <p className="muted">
                    <strong>Brechas esenciales pendientes:</strong>{' '}
                    {card.gapSkills.length > 0 ? card.gapSkills.join(', ') : 'Sin brechas esenciales'}
                  </p>

                  <div>
                    <strong>Siguientes pasos sugeridos:</strong>
                    <ul>
                      {card.actionableSteps.map((step) => (
                        <li key={step}>{step}</li>
                      ))}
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
