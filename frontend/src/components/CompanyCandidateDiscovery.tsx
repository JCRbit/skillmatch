import { useEffect, useState } from 'react'
import { fetchPseudonymizedCandidatesBatch } from '../api/pseudonymizedCandidates'
import type { PseudonymizedCandidateProfile } from '../types/pseudonymizedCandidate'

interface CompanyCandidateDiscoveryProps {
  accessToken?: string | null
  initialIds?: number[]
  interestedIds?: number[]
  onToggleInterest?: (candidateId: number) => void
  batchFetcher?: (
    ids: number[],
    accessToken?: string | null,
  ) => Promise<PseudonymizedCandidateProfile[]>
}

const DEFAULT_IDS = [1, 2, 3]

export function CompanyCandidateDiscovery({
  accessToken,
  initialIds = DEFAULT_IDS,
  interestedIds: controlledInterestedIds,
  onToggleInterest,
  batchFetcher = fetchPseudonymizedCandidatesBatch,
}: CompanyCandidateDiscoveryProps) {
  const [profiles, setProfiles] = useState<PseudonymizedCandidateProfile[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [idInput, setIdInput] = useState(initialIds.join(', '))
  const [localInterestedIds, setLocalInterestedIds] = useState<number[]>([])
  const [statusMessage, setStatusMessage] = useState<string | null>(null)
  const interestedIds = onToggleInterest ? (controlledInterestedIds ?? []) : localInterestedIds

  useEffect(() => {
    let active = true
    batchFetcher(initialIds, accessToken)
      .then((loaded) => {
        if (!active) return
        setError(null)
        setProfiles(loaded)
      })
      .catch((err: unknown) => {
        if (!active) return
        setError(
          err instanceof Error
            ? err.message
            : 'No se pudieron cargar los perfiles seudonimizados',
        )
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [accessToken, batchFetcher, initialIds])

  function handleSearchSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const parsedIds = idInput
      .split(',')
      .map((part) => Number(part.trim()))
      .filter((num) => Number.isInteger(num) && num > 0)
    if (parsedIds.length === 0) {
      setStatusMessage(
        'Introduce al menos un ID numérico válido de candidato (ej. 1, 2, 3).',
      )
      return
    }
    setStatusMessage(null)
    void batchFetcher(parsedIds, accessToken)
      .then((loaded) => {
        setError(null)
        setProfiles(loaded)
        if (loaded.length === 0) {
          setStatusMessage(
            'No hay perfiles compartidos visibles para los IDs indicados.',
          )
        }
      })
      .catch((err: unknown) => {
        setError(
          err instanceof Error
            ? err.message
            : 'Error al buscar perfiles seudonimizados',
        )
      })
  }

  function toggleInterest(candidateId: number) {
    const exists = interestedIds.includes(candidateId)
    if (exists) {
      setLocalInterestedIds((prev) => prev.filter((id) => id !== candidateId))
      setStatusMessage(
        `Interés retirado para el perfil seudonimizado #${candidateId}.`,
      )
    } else {
      setLocalInterestedIds((prev) => [...prev, candidateId])
      setStatusMessage(
        `Interés expresado en el perfil seudonimizado #${candidateId} (blind hiring activo).`,
      )
    }
  }

  return (
    <section aria-label="Descubrimiento de perfiles seudonimizados">
      <h2>Descubrimiento de perfiles seudonimizados</h2>
      <p className="muted">
        Vista bajo <strong>blind hiring</strong>: solo se muestran campos
        compartidos sin identidad, contacto ni enlaces externos. Sin decisión
        automática.
      </p>
      <details className="vacancy-chat-details">
        <summary>Búsqueda avanzada por ID (demo técnico)</summary>
        <p className="muted">En el flujo real la empresa no debería introducir IDs manualmente. Este acceso queda como herramienta técnica/demo.</p>
      <form className="auth-form" onSubmit={handleSearchSubmit}>
        <label className="field">
          <span>IDs de candidato (separados por coma)</span>
          <input
            type="text"
            aria-label="ID de candidato"
            value={idInput}
            onChange={(e) => setIdInput(e.target.value)}
          />
        </label>
        <div className="hero-actions">
          <button type="submit" className="btn btn--secondary">
            Consultar perfiles
          </button>
        </div>
      </form>
      </details>
      {statusMessage && (
        <p role="status" className="info-card">
          {statusMessage}
        </p>
      )}
      {loading && <p className="muted">Cargando perfiles seudonimizados...</p>}
      {!loading && error && (
        <div role="alert" className="form-error">
          <p>{error}</p>
          <button type="button" className="btn btn--secondary" onClick={() => {
            const parsedIds = idInput.split(',').map((part) => Number(part.trim())).filter((n) => Number.isInteger(n) && n > 0)
            if (parsedIds.length === 0) return
            setLoading(true); setError(null)
            void batchFetcher(parsedIds, accessToken).then(setProfiles).catch((err: unknown) => setError(err instanceof Error ? err.message : 'Error al buscar perfiles seudonimizados')).finally(() => setLoading(false))
          }}>Reintentar</button>
        </div>
      )}
      {!loading && !error && profiles.length === 0 && (
        <div className="info-card">
          <p className="muted">
            No hay perfiles seudonimizados compartidos disponibles para mostrar.
          </p>
        </div>
      )}
      {!loading && !error && profiles.length > 0 && (
        <div className="role-grid">
          {profiles.map((profile) => {
            const isInterested = interestedIds.includes(profile.candidate_id)
            return (
              <article key={profile.candidate_id} className="info-card">
                <p className="eyebrow">
                  Candidato seudonimizado #{profile.candidate_id}
                  {profile.seniority ? ` · ${profile.seniority}` : ''}
                </p>
                <h3>
                  {profile.role_track ?? `Perfil técnico #${profile.candidate_id}`}
                </h3>
                {profile.summary && <p className="muted">{profile.summary}</p>}
                <p className="muted">
                  <strong>Competencias:</strong>{' '}
                  {profile.skills.length > 0
                    ? profile.skills.join(', ')
                    : 'Sin competencias declaradas'}
                </p>
                <p className="muted">
                  <strong>Evidencias compartidas:</strong>{' '}
                  {profile.evidences.length > 0
                    ? profile.evidences.join(', ')
                    : 'Sin evidencias compartidas'}
                </p>
                <div className="hero-actions">
                  <button
                    type="button"
                    className={isInterested ? 'btn btn--ghost' : 'btn btn--primary'}
                    aria-pressed={isInterested}
                    onClick={() => toggleInterest(profile.candidate_id)}
                  >
                    {isInterested ? 'Retirar interés' : 'Expresar interés'}
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </section>
  )
}