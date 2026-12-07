import { useTranslation } from 'react-i18next'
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

function formatDate(value: string | null | undefined, locale: string): string | null {
  if (!value) return null

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value

  return new Intl.DateTimeFormat(locale, {
    dateStyle: 'medium',
  }).format(date)
}

function EvidenceItem({
  evidence,
  sourceLabel,
  locale,
}: {
  evidence: MatchRequirementEvidenceRead
  sourceLabel: (source: string) => string
  locale: string
}) {
  const { t } = useTranslation('matching')
  return (
    <li className="fit-evidence">
      <strong>{evidence.label || sourceLabel(evidence.source)}</strong>
      <span>{sourceLabel(evidence.source)}</span>
      {evidence.detail && <p>{evidence.detail}</p>}
      {evidence.observed_at && (
        <small>{t('requirementFitCard.observed', { date: formatDate(evidence.observed_at, locale) ?? '' })}</small>
      )}
    </li>
  )
}

function RequirementItem({
  result,
  stateLabel,
  sourceLabel,
  locale,
}: {
  result: MatchRequirementRead
  stateLabel: (state: FitState) => string
  sourceLabel: (source: string) => string
  locale: string
}) {
  const { t } = useTranslation('matching')
  return (
    <article className="fit-requirement">
      <div className="fit-requirement__header">
        <h4>{result.requirement}</h4>
        <span
          className={`fit-state fit-state--${result.state}`}
          role="status"
          aria-label={t('requirementFitCard.stateAria', { state: stateLabel(result.state) })}
        >
          {stateLabel(result.state)}
        </span>
      </div>

      <p>{result.explanation}</p>

      <p className="fit-requirement__source">
        <strong>{t('requirementFitCard.source')}</strong>{' '}
        {sourceLabel(result.source)}
      </p>

      {result.observed_at && (
        <p className="fit-requirement__date">
          <strong>{t('requirementFitCard.observedLabel')}</strong> {formatDate(result.observed_at, locale)}
        </p>
      )}

      {result.evidences && result.evidences.length > 0 ? (
        <div className="fit-evidence-list">
          <h5>{t('requirementFitCard.evidences')}</h5>
          <ul>
            {result.evidences.map((evidence, index) => (
              <EvidenceItem
                key={`${evidence.source}-${evidence.label ?? index}-${index}`}
                evidence={evidence}
                sourceLabel={sourceLabel}
                locale={locale}
              />
            ))}
          </ul>
        </div>
      ) : (
        <p className="muted">{t('requirementFitCard.noEvidences')}</p>
      )}
    </article>
  )
}

export function RequirementFitCard({
  fitCard,
  matchRun,
}: RequirementFitCardProps) {
  const { t, i18n } = useTranslation('matching')
  const locale = i18n.language === 'en' ? 'en-GB' : 'es-ES'

  const stateLabel = (state: FitState) => t(`requirementFitCard.states.${state}`)
  const sourceLabel = (source: string) => t(`requirementFitCard.sources.${source}`, { defaultValue: source })

  const groups: {
    title: string
    results: MatchRequirementRead[]
  }[] = [
    { title: t('requirementFitCard.groups.essential'), results: fitCard.essential_results },
    { title: t('requirementFitCard.groups.desirable'), results: fitCard.desirable_results },
    { title: t('requirementFitCard.groups.objective'), results: fitCard.objective_results },
  ]

  const coverage = fitCard.evidence_coverage
  const ratio = coverage.ratio

  return (
    <section className="requirement-fit-card" aria-label={t('requirementFitCard.aria')}>
      <header className="requirement-fit-card__header">
        <h3>{t('requirementFitCard.title')}</h3>
        <p className="muted">{t('requirementFitCard.subtitle')}</p>
      </header>

      {matchRun.is_stale && (
        <div className="fit-stale" role="status">
          {t('requirementFitCard.stale')}
        </div>
      )}

      <div className="fit-coverage">
        <h4>{t('requirementFitCard.coverageTitle')}</h4>
        <p>
          <strong>
            {t('requirementFitCard.coverageCount', { numerator: coverage.numerator, denominator: coverage.denominator })}
          </strong>{' '}
          {t('requirementFitCard.coverageCountTail')}
        </p>
        <p className="muted">
          {ratio == null
            ? t('requirementFitCard.noSkillRequirements')
            : t('requirementFitCard.coverageRatio', {
                ratio: new Intl.NumberFormat(locale, {
                  style: 'percent',
                  maximumFractionDigits: 1,
                }).format(ratio),
              })}
          {' '}{t('requirementFitCard.coverageDisclaimer')}
        </p>
      </div>

      {groups.map((group) => (
        <section className="fit-group" key={group.title}>
          <h4>{group.title}</h4>
          {group.results.length === 0 ? (
            <p className="muted">{t('requirementFitCard.noRequirementsInCategory')}</p>
          ) : (
            <div className="fit-group__items">
              {group.results.map((result, index) => (
                <RequirementItem
                  key={`${result.kind}-${result.requirement}-${index}`}
                  result={result}
                  stateLabel={stateLabel}
                  sourceLabel={sourceLabel}
                  locale={locale}
                />
              ))}
            </div>
          )}
        </section>
      ))}

      <footer className="fit-metadata">
        <span>{t('requirementFitCard.rules', { version: matchRun.rule_version })}</span>
        <span>{t('requirementFitCard.runAt', { date: formatDate(matchRun.run_at, locale) ?? '' })}</span>
        <span>{t('requirementFitCard.runId', { id: matchRun.run_id })}</span>
      </footer>

      <p className="muted fit-disclaimer">
        {t('requirementFitCard.disclaimer')}
      </p>
    </section>
  )
}
