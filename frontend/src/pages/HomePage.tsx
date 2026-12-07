import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/useAuth'

export function HomePage() {
  const { isAuthenticated, session } = useAuth()
  const { t } = useTranslation()

  return (
    <div className="landing">
      <section className="landing-hero">
        <div className="landing-hero__content">
          <p className="eyebrow">{t('home.eyebrow')}</p>
          <h1>{t('home.title')} <span className="text-accent">{t('home.titleAccent')}</span></h1>
          <p className="lead">{t('home.lead')}</p>

          <div className="hero-actions">
            {isAuthenticated && session ? (
              <Link
                to={session.role === 'empresa' ? '/empresa' : '/talento'}
                className="btn btn--primary"
              >
                {t('home.goToDashboard')}
              </Link>
            ) : (
              <>
                <Link to="/register?role=talento" className="btn btn--primary">
                  {t('home.ctaTalent')}
                </Link>
                <Link to="/register?role=empresa" className="btn btn--secondary">
                  {t('home.ctaCompany')}
                </Link>
              </>
            )}
          </div>

          <div className="landing-trust">
            <span>{t('home.trust1')}</span>
            <span>{t('home.trust2')}</span>
            <span>{t('home.trust3')}</span>
          </div>
        </div>

        <div className="landing-hero__visual" aria-hidden="true">
          <img src="/hero-illustration.png" alt="" className="landing-hero__image landing-hero__image--logo" />
          <div className="landing-hero__overlay" />
        </div>
      </section>

      <section className="landing-section">
        <div className="role-grid">
          <article className="info-card landing-card">
            <p className="eyebrow">{t('home.talentEyebrow')}</p>
            <h2>{t('home.talentTitle')}</h2>
            <p>{t('home.talentText')}</p>
          </article>
          <article className="info-card landing-card">
            <p className="eyebrow">{t('home.companyEyebrow')}</p>
            <h2>{t('home.companyTitle')}</h2>
            <p>{t('home.companyText')}</p>
          </article>
        </div>
      </section>
    </div>
  )
}
