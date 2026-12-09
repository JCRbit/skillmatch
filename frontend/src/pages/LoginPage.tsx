import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { GoogleSignInButton } from '../components/GoogleSignInButton'
import { useAuth } from '../context/useAuth'

interface LocationState {
  from?: string
}

export function LoginPage() {
  const { login, loginWithGoogle, isLoading, error, clearError } = useAuth()
  const { t } = useTranslation('auth')
  const navigate = useNavigate()
  const location = useLocation()

  const state = (location.state as LocationState | null) ?? null

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [validationError, setValidationError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    clearError()
    setValidationError(null)

    const trimmedEmail = email.trim()

    if (!trimmedEmail || !password) {
      setValidationError(t('validationRequired'))
      return
    }

    try {
      const assignedRole = await login({
        email: trimmedEmail,
        password,
      })

      const roleHome = assignedRole === 'empresa' ? '/empresa' : '/talento'
      const requestedDestination = state?.from

      const destination =
        requestedDestination === roleHome ||
        requestedDestination?.startsWith(`/`)
          ? requestedDestination
          : roleHome

      navigate(destination, { replace: true })
    } catch {
      // Error state is already stored in AuthContext
    }
  }

  const rawError = validationError ?? error
  const isGoogleConflict = rawError === 'GOOGLE_ACCOUNT_LINK_REQUIRED'

  return (
    <section className="auth-card">
      <h1>{t('loginTitle')}</h1>

      <p className="muted">{t('loginSubtitle')}</p>

      <form onSubmit={handleSubmit} className="auth-form" noValidate>
        <label className="field">
          <span>{t('email')}</span>
          <input
            type="email"
            name="email"
            autoComplete="email"
            placeholder={t('emailPlaceholder')}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>

        <label className="field">
          <span>{t('password')}</span>
          <input
            type="password"
            name="password"
            autoComplete="current-password"
            placeholder="********"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>

        {isGoogleConflict ? (
          <div className="form-error" role="alert" style={{ marginTop: 12 }}>
            <p style={{ margin: 0, fontWeight: 600 }}>{t('googleConflictTitle')}</p>
            <p style={{ margin: '8px 0 0' }}>{t('googleConflictBody')}</p>
            <p style={{ margin: '10px 0 0' }}>
              <Link to="/forgot-password">{t('googleConflictForgot')}</Link>
            </p>
          </div>
        ) : null}
        {rawError && !isGoogleConflict ? (
          <p className="form-error" role="alert">
            {rawError}
          </p>
        ) : null}

        <button type="submit" className="btn btn--primary btn--full" disabled={isLoading}>
          {isLoading ? t('loggingIn') : t('loginButton')}
        </button>
      </form>

      <div className="auth-divider"><span>{t('or', { defaultValue: 'o' })}</span></div>
      <GoogleSignInButton onCredential={async (credential, nonce) => {
        try {
          const role = await loginWithGoogle(credential, undefined, nonce)
          navigate(role === 'empresa' ? '/empresa' : '/talento', { replace: true })
        } catch { /* error in context */ }
      }} />

      <p className="auth-footer">
        <Link to="/forgot-password">{t('forgotPassword')}</Link>
      </p>
      <p className="auth-footer">
        {t('noAccount')} <Link to="/register">{t('createOne')}</Link>
      </p>
    </section>
  )
}
