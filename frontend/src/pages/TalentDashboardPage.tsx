import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listCandidateMatches, releaseMatchContact, type MatchRecord } from '../api/interactions'
import { useAuth } from '../context/useAuth'
import { CandidateOpportunitiesBoard } from '../components/CandidateOpportunitiesBoard'
import { RoleCardsComparison } from '../components/RoleCardsComparison'

export function TalentDashboardPage() {
  const { session } = useAuth()
  const [matches, setMatches] = useState<MatchRecord[]>([])
  const [isFetchingMatches, setIsFetchingMatches] = useState(false)
  const [loadingError, setLoadingError] = useState<string | null>(null)
  const [savingMatchId, setSavingMatchId] = useState<number | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  useEffect(() => {
    const token = session?.accessToken
    if (!token) return
    let active = true
    Promise.resolve().then(() => {
      if (active) setIsFetchingMatches(true)
    })
    listCandidateMatches(token)
      .then((result) => {
        if (active) {
          setLoadingError(null)
          setMatches(result)
        }
      })
      .catch(() => {
        if (active) setLoadingError('No se pudieron cargar tus matches. Inténtalo de nuevo.')
      })
      .finally(() => {
        if (active) setIsFetchingMatches(false)
      })
    return () => {
      active = false
    }
  }, [session?.accessToken])

  const isLoadingMatches = Boolean(session?.accessToken) && isFetchingMatches

  async function handleReleaseContact(matchId: number) {
    if (!session?.accessToken) return
    setSavingMatchId(matchId)
    setActionError(null)
    try {
      const updated = await releaseMatchContact(session.accessToken, matchId)
      setMatches((current) => current.map((match) => (match.id === matchId ? updated : match)))
    } catch {
      setActionError('No se pudo liberar el contacto. Actualiza la lista e inténtalo de nuevo.')
    } finally {
      setSavingMatchId(null)
    }
  }

  return (
    <section className="dashboard-card">
      <p className="eyebrow">Espacio protegido · Rol Talento</p>
      <h1>Panel del Talento</h1>
      <p className="lead">
        Sesión activa como <strong>{session?.email}</strong>. Desde aquí
        explorarás oportunidades alineadas con tus competencias y gestionarás tu
        interés con control de privacidad.
      </p>
      <p>
        <Link to="/talento/proyectos" className="btn btn--primary">
          Mis proyectos y evidencias
        </Link>
      </p>
      <section className="interaction-panel" aria-labelledby="candidate-matches-heading">
        <h2 id="candidate-matches-heading">Matches y solicitudes</h2>
        <p>El contacto de la empresa solo se comparte cuando tú lo autorizas para ese match.</p>
        {isLoadingMatches && <p role="status">Cargando matches…</p>}
        {loadingError && <p role="alert">{loadingError}</p>}
        {actionError && <p role="alert">{actionError}</p>}
        {!isLoadingMatches && !loadingError && matches.length === 0 && (
          <p>Aún no tienes matches mutuos. Cuando una empresa también muestre interés, aparecerán aquí.</p>
        )}
        {matches.length > 0 && (
          <ul className="interaction-list">
            {matches.map((match) => (
              <li key={match.id} className="interaction-list__item">
                <strong>Oportunidad #{match.vacancy_id}</strong>
                {match.state === 'closed' ? (
                  <p>Match cerrado. El contacto ya no está disponible.</p>
                ) : match.contact_released && match.contact ? (
                  <p>
                    Contacto autorizado: {match.contact.name} ·{' '}
                    <a href={`mailto:${match.contact.email}`}>{match.contact.email}</a>
                  </p>
                ) : (
                  <div>
                    <p>Hay interés mutuo. La empresa aún no puede ver tus datos de contacto.</p>
                    <button
                      className="btn btn--primary"
                      type="button"
                      disabled={savingMatchId === match.id}
                      onClick={() => void handleReleaseContact(match.id)}
                    >
                      {savingMatchId === match.id
                        ? 'Guardando…'
                        : 'Autorizar compartir mi contacto'}
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
      <RoleCardsComparison accessToken={session?.accessToken} />
      <CandidateOpportunitiesBoard accessToken={session?.accessToken} />
    </section>
  )
}
