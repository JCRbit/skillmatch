import type {
  MatchFitCardRead,
  MatchRunRead,
  MatchRequirementRead,
  MatchRequirementEvidenceRead,
  FitState,
} from '../api/matching'

interface RequirementFitCardProps {
  fitCard: MatchFitCardRead
  matchRun: MatchRunRead
}

const STATE_LABELS: Record<FitState, string> = {
  covered: 'Cubierto',
  partial: 'Parcialmente cubierto',
  pending: 'Pendiente de evidencia',
  not_covered: 'Sin cobertura',
}

const SOURCE_LABELS: Record<string, string> = {
  declared_skill: 'Competencia declarada',
  confirmed_evidence: 'Evidencia confirmada',
  corrected_evidence: 'Evidencia corregida',
  proposed_evidence: 'Evidencia propuesta',
  profile: 'Perfil',
  none: 'Sin fuente',
}

const GROUPS: {
  title: string
  results: (card: MatchFitCardRead) => MatchRequirementRead[]
}[] = [
  {
    title: 'Requisitos esenciales',
    results: (card) => card.essential_results,
  },
  {
    title: 'Requisitos deseables',
    results: (card) => card.desirable_results,
  },
  {
    title: 'Condiciones objetivas',
    results: (card) => card.objective_results,
  },
]

function formatDate(value?: string | null): string | null {
  if (!value) return null

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value

  return new Intl.DateTimeFormat('es-ES', {
    dateStyle: 'medium',
  }).format(date)
}

function EvidenceItem({
  evidence,
}: {
  evidence: MatchRequirementEvidenceRead
}) {
  return (
    <li className="fit-evidence">
      <strong>{evidence.label || SOURCE_LABELS[evidence.source] || evidence.source}</strong>
      <span>{SOURCE_LABELS[evidence.source] || evidence.source}</span>
      {evidence.detail && <p>{evidence.detail}</p>}
      {evidence.observed_at && (
        <small>Observada: {formatDate(evidence.observed_at)}</small>
      )}
    </li>
  )
}

function RequirementItem({
  result,
}: {
  result: MatchRequirementRead
}) {
  return (
    <article className="fit-requirement">
      <div className="fit-requirement__header">
        <h4>{result.requirement}</h4>
        <span
          className={`fit-state fit-state--${result.state}`}
          role="status"
          aria-label={`Estado: ${STATE_LABELS[result.state]}`}
        >
          {STATE_LABELS[result.state]}
        </span>
      </div>

      <p>{result.explanation}</p>

      <p className="fit-requirement__source">
        <strong>Fuente:</strong>{' '}
        {SOURCE_LABELS[result.source] || result.source}
      </p>

      {result.observed_at && (
        <p className="fit-requirement__date">
          <strong>Observado:</strong> {formatDate(result.observed_at)}
        </p>
      )}

      {result.evidences && result.evidences.length > 0 ? (
        <div className="fit-evidence-list">
          <h5>Evidencias</h5>
          <ul>
            {result.evidences.map((evidence, index) => (
              <EvidenceItem
                key={`${evidence.source}-${evidence.label ?? index}-${index}`}
                evidence={evidence}
              />
            ))}
          </ul>
        </div>
      ) : (
        <p className="muted">No hay evidencias asociadas a este requisito.</p>
      )}
    </article>
  )
}

export function RequirementFitCard({
  fitCard,
  matchRun,
}: RequirementFitCardProps) {
  const coverage = fitCard.evidence_coverage
  const ratio = coverage.ratio

  return (
    <section className="requirement-fit-card" aria-label="Ficha de encaje por requisito">
      <header className="requirement-fit-card__header">
        <h3>Ficha de encaje por requisito</h3>
        <p className="muted">
          Evaluación explicable basada en requisitos y evidencias disponibles.
        </p>
      </header>

      {matchRun.is_stale && (
        <div className="fit-stale" role="status">
          Esta ficha está desactualizada porque han cambiado los datos utilizados
          en la evaluación. La información mostrada corresponde a la última
          ejecución guardada.
        </div>
      )}

      <div className="fit-coverage">
        <h4>Cobertura de evidencia</h4>
        <p>
          <strong>
            {coverage.numerator} de {coverage.denominator}
          </strong>{' '}
          requisitos de competencias tienen alguna evidencia disponible.
        </p>
        <p className="muted">
          {ratio == null
            ? 'No hay requisitos de competencias que evaluar.'
            : `Cobertura de evidencia: ${new Intl.NumberFormat('es-ES', {
                style: 'percent',
                maximumFractionDigits: 1,
              }).format(ratio)}.`}
          {' '}Este dato mide disponibilidad de evidencias, no idoneidad ni
          probabilidad de contratación.
        </p>
      </div>

      {GROUPS.map((group) => {
        const results = group.results(fitCard)

        return (
          <section className="fit-group" key={group.title}>
            <h4>{group.title}</h4>
            {results.length === 0 ? (
              <p className="muted">No hay requisitos en esta categoría.</p>
            ) : (
              <div className="fit-group__items">
                {results.map((result, index) => (
                  <RequirementItem
                    key={`${result.kind}-${result.requirement}-${index}`}
                    result={result}
                  />
                ))}
              </div>
            )}
          </section>
        )
      })}

      <footer className="fit-metadata">
        <span>Reglas: {matchRun.rule_version}</span>
        <span>Ejecutado: {formatDate(matchRun.run_at)}</span>
        <span>Identificador: {matchRun.run_id}</span>
      </footer>

      <p className="muted fit-disclaimer">
        Un requisito pendiente o sin cobertura no implica rechazo automático.
        La evaluación es informativa y requiere revisión humana.
      </p>
    </section>
  )
}
