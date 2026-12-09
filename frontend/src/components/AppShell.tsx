import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../context/useAuth'
import { persistLocale, type SupportedLocale } from '../i18n'

export function AppShell() {
  const { t, i18n } = useTranslation()
  const { session, isAuthenticated, logout } = useAuth()
  const navigate = useNavigate()

  function handleLogout() {
    logout()
    navigate('/login')
  }

  async function changeLocale(locale: SupportedLocale) {
    if (i18n.language !== locale) {
      await i18n.changeLanguage(locale)
    }
    persistLocale(locale)
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header__inner">
          <Link to="/" className="brand" aria-label={t('nav.home', { defaultValue: 'Inicio' })}>
            <img src="/skillmatch-logo.png" alt="" aria-hidden="true" className="brand__logo" />
            <span>SkillMatch</span>
          </Link>

                    <nav className="nav-links" aria-label={t('nav.ariaLabel', { defaultValue: 'Navegaci?n principal' })}>
            <NavLink to="/" end>
              {t('nav.home', { defaultValue: 'Inicio' })}
            </NavLink>
            <NavLink to="/como-funciona">{t('nav.howItWorks', { defaultValue: 'C?mo funciona' })}</NavLink>

            {isAuthenticated && session ? (
              <>
                <NavLink
                  to={session.role === 'empresa' ? '/empresa' : '/talento'}
                >
                  {session.role === 'empresa'
                    ? t('nav.companyDashboard', { defaultValue: 'Panel Empresa' })
                    : t('nav.talentDashboard', { defaultValue: 'Panel Talento' })}
                </NavLink>
                <span className="session-pill">
                  {session.email} ({session.role})
                </span>
                <button
                  type="button"
                  className="btn btn--ghost"
                  onClick={handleLogout}
                >
                  Cerrar sesión
                </button>
              </>
            ) : (
              <>
                <NavLink to="/login">{t('nav.login', { defaultValue: 'Iniciar sesi?n' })}</NavLink>
              </>
            )}
            <div className="lang-switch" aria-label={t('language.switcher', { defaultValue: 'Idioma' })}>
              <button type="button" className={`btn btn--sm ${i18n.language?.startsWith('es') ? 'btn--primary' : 'btn--ghost'}`} onClick={() => void changeLocale('es')}>ES</button>
              <button type="button" className={`btn btn--sm ${i18n.language?.startsWith('en') ? 'btn--primary' : 'btn--ghost'}`} onClick={() => void changeLocale('en')}>EN</button>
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
