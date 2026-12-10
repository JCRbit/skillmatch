import type { CompanyCandidateInterestRecord, MatchRecord } from '../api/interactions'

interface CompanyMatchStatusPanelProps {
  items: CompanyCandidateInterestRecord[]
  matches: MatchRecord[]
  vacancyTitles: Map<number, string>
  pendingInterestKey: string | null
  onExpressInterest: (item: CompanyCandidateInterestRecord) => void
}

function interestKey(item: CompanyCandidateInterestRecord): string {
  return `${item.vacancy_id}:${item.candidate_id}`
}

export function CompanyMatchStatusPanel({
  items,
  matches,
  vacancyTitles,
  pendingInterestKey,
  onExpressInterest,
}: CompanyMatchStatusPanelProps) {
  return (
    <section className="company-requests" aria-label="Candidatos interesados en mis vacantes">
      <div className="company-requests__heading">
        <div>
          <h2>Candidatos interesados</h2>
          <p className="muted">
            Perfiles seudonimizados. El interés mutuo no revela los datos de contacto hasta que el
            candidato los autoriza.
          </p>
        </div>
        <span className="count-badge" aria-label={`${items.length} intereses recibidos`}>
          {items.length}
        </span>
      </div>

      {items.length === 0 ? (
        <div className="info-card company-requests__empty">
          <h3>Aún no hay candidatos interesados</h3>
          <p className="muted">
            Cuando alguien muestre interés en una de tus vacantes, su perfil compartido aparecerá aquí.
          </p>
        </div>
      ) : (
        <div className="role-grid company-interest-grid">
          {items.map((item) => {
            const key = interestKey(item)
            const match = matches.find(
              (candidateMatch) =>
                candidateMatch.candidate_id === item.candidate_id &&
                candidateMatch.vacancy_id === item.vacancy_id &&
                candidateMatch.state === 'active',
            )
            const isSubmitting = pendingInterestKey === key

            return (
              <article key={key} className="info-card company-interest-card">
                <div className="company-interest-card__top">
                  <div>
                    <p className="eyebrow">Perfil seudonimizado #{item.candidate_id}</p>
                    <h3>{item.profile.display_name}</h3>
                  </div>
                  <span className={match ? 'status-pill status-pill--matched' : 'status-pill'}>
                    {match ? 'Interés mutuo' : 'Interés recibido'}
                  </span>
                </div>

                <p className="muted company-interest-card__vacancy">
                  <strong>Vacante:</strong> {vacancyTitles.get(item.vacancy_id) ?? `#${item.vacancy_id}`}
                </p>
                {item.profile.summary && <p>{item.profile.summary}</p>}
                {item.profile.city && <p className="muted">{item.profile.city}</p>}
                {item.profile.skills && item.profile.skills.length > 0 && (
                  <ul className="skill-chips" aria-label="Competencias compartidas">
                    {item.profile.skills.map((skill) => (
                      <li key={`${skill.name}-${skill.level}`}>{skill.name}</li>
                    ))}
                  </ul>
                )}
                <p className="muted company-interest-card__date">
                  Interés recibido{' '}
                  <time dateTime={item.created_at}>
                    {new Date(item.created_at).toLocaleDateString('es-ES')}
                  </time>
                </p>

                {match ? (
                  <p className="company-interest-card__next-step">
                    {match.contact_released && match.contact
                      ? 'El candidato autorizó compartir sus datos. Consulta el match abajo.'
                      : 'Has expresado interés. Espera la autorización del candidato para acceder a sus datos.'}
                  </p>
                ) : (
                  <button
                    type="button"
                    className="btn btn--primary"
                    disabled={isSubmitting}
                    onClick={() => onExpressInterest(item)}
                  >
                    {isSubmitting ? 'Registrando…' : 'Mostrar interés'}
                  </button>
                )}
              </article>
            )
          })}
        </div>
      )}

      {matches.length > 0 && (
        <section className="company-mutual-matches" aria-labelledby="mutual-matches-heading">
          <h2 id="mutual-matches-heading">Matches mutuos</h2>
          <ul className="interaction-list">
            {matches.map((match) => (
              <li key={match.id} className="interaction-list__item">
                <strong>
                  Perfil #{match.candidate_id} · {vacancyTitles.get(match.vacancy_id) ?? `Vacante #${match.vacancy_id}`}
                </strong>
                {match.state === 'closed' ? (
                  <p>Match cerrado.</p>
                ) : match.contact_released && match.contact ? (
                  <p className="form-success company-match-contact">
                    Contacto autorizado: {match.contact.name} ·{' '}
                    <a href={`mailto:${match.contact.email}`}>{match.contact.email}</a>
                  </p>
                ) : (
                  <p className="muted">
                    Interés mutuo. El contacto aparecerá cuando el candidato lo autorice.
                  </p>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </section>
  )
}
