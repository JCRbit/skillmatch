import { useTranslation } from 'react-i18next'

export function HowItWorksPage() {
  const { t } = useTranslation()
  return (
    <div className="landing">
      <section className="page-header">
        <p className="eyebrow">{t('how.eyebrow')}</p>
        <h1>{t('how.title')}</h1>
        <p className="lead">{t('how.lead')}</p>
      </section>

      <section className="landing-section">
        <div className="steps-grid">
          <article className="step-card">
            <span className="step-card__num">1</span>
            <h3>{t('how.s1t')}</h3>
            <p>{t('how.s1d')}</p>
          </article>
          <article className="step-card">
            <span className="step-card__num">2</span>
            <h3>{t('how.s2t')}</h3>
            <p>{t('how.s2d')}</p>
          </article>
          <article className="step-card">
            <span className="step-card__num">3</span>
            <h3>{t('how.s3t')}</h3>
            <p>{t('how.s3d')}</p>
          </article>
        </div>
      </section>

      <section className="landing-section">
        <div className="section-heading">
          <p className="eyebrow">{t('how.principles')}</p>
          <h2>{t('how.trustTitle')}</h2>
        </div>
        <div className="role-grid">
          <article className="info-card landing-card">
            <h3>{t('how.p1t')}</h3>
            <p>{t('how.p1d')}</p>
          </article>
          <article className="info-card landing-card">
            <h3>{t('how.p2t')}</h3>
            <p>{t('how.p2d')}</p>
          </article>
          <article className="info-card landing-card">
            <h3>{t('how.p3t')}</h3>
            <p>{t('how.p3d')}</p>
          </article>
        </div>
      </section>
    </div>
  )
}
