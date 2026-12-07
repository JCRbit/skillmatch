import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/useAuth'
import { persistLocale, type SupportedLocale } from '../i18n'

export function AppShell() {
  const { session, isAuthenticated, logout } = useAuth()
  const navigate = useNavigate()
  const { t, i18n } = useTranslation()

  function handleLogout() {
    logout()
    navigate('/login')
  }

  function changeLocale(locale: SupportedLocale) {
    void i18n.changeLanguage(locale)
    persistLocale(locale)
  }

  const current = i18n.resolvedLanguage?.startsWith('en') ? 'en' : 'es'

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header__inner">
          <Link to="/" className="brand">
            <img src="/skillmatch-logo.png" alt="SkillMatch" className="brand__logo" />
            <span>SkillMatch</span>
          </Link>

          <nav className="nav-links" aria-label={t('nav.mainLabel')}>
            <NavLink to="/" end>
              {t('nav.home')}
            </NavLink>
            <NavLink to="/como-funciona">{t('nav.howItWorks')}</NavLink>

            {isAuthenticated && session ? (
              <>
                <NavLink to={session.role === 'empresa' ? '/empresa' : '/talento'}>
                  {session.role === 'empresa'
                    ? t('dashboardTitle', { ns: 'company' })
                    : t('dashboardTitle', { ns: 'candidate' })}
                </NavLink>
                <span className="session-pill">
                  {session.email} ({session.role})
                </span>
                <button type="button" className="btn btn--ghost" onClick={handleLogout}>
                  {t('nav.logout')}
                </button>
              </>
            ) : (
              <>
                <NavLink to="/login">{t('nav.login')}</NavLink>
              </>
            )}

            <div className="lang-switch" aria-label={t('language.label')}>
              <button
                type="button"
                className={current === 'es' ? 'btn btn--ghost btn--active' : 'btn btn--ghost'}
                onClick={() => changeLocale('es')}
                aria-pressed={current === 'es'}
                title={t('language.switchToEs')}
              >
                ES
              </button>
              <button
                type="button"
                className={current === 'en' ? 'btn btn--ghost btn--active' : 'btn btn--ghost'}
                onClick={() => changeLocale('en')}
                aria-pressed={current === 'en'}
                title={t('language.switchToEn')}
              >
                EN
              </button>
            </div>
          </nav>
        </div>
      </header>

      <main className="app-main">
        <Outlet />
      </main>
    </div>
  )
}
