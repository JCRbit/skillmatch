import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { GoogleSignInButton } from '../components/GoogleSignInButton'
import { useAuth } from '../context/useAuth'
import { requestEmailVerification } from '../api/client'
import type { UserRole } from '../types/auth'

export function RegisterPage() {
  const { register, loginWithGoogle, isLoading, error, clearError } = useAuth()
  const { t } = useTranslation('auth')
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const initialRole = searchParams.get('role') === 'empresa' ? 'empresa' : 'talento'

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<UserRole>(initialRole)
  const [validationError, setValidationError] = useState<string | null>(null)
  const [registeredEmail, setRegisteredEmail] = useState<string | null>(null)
  const [registeredRole, setRegisteredRole] = useState<UserRole | null>(null)
  const [resendStatus, setResendStatus] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    clearError()
    setValidationError(null)

    const trimmedEmail = email.trim()

    if (!trimmedEmail || !trimmedEmail.includes('@')) {
      setValidationError(t('invalidEmail'))
      return
    }

    if (password.length < 12 || password.length > 128) {
      setValidationError(t('invalidPasswordLength'))
      return
    }

    try {
      const assignedRole = await register({
        email: trimmedEmail,
        password,
        role,
      })
      setRegisteredEmail(trimmedEmail)
      setRegisteredRole(assignedRole)
    } catch {
      // Error state is already stored in AuthContext
    }
  }

  const activeError = validationError ?? error

  async function handleResend() {
    if (!registeredEmail) return
    setResendStatus(null)
    try {
      await requestEmailVerification(registeredEmail)
      setResendStatus(t('verificationSent'))
    } catch {
      setResendStatus(t('errors.generic'))
    }
  }

  if (registeredEmail && registeredRole) {
    return (
      <section className="auth-card">
        <h1>{t('verifyTitle')}</h1>
        <p className="muted">{t('verificationSent')}</p>
        {resendStatus ? <p className="muted" role="status">{resendStatus}</p> : null}
        <div className="auth-actions">
          <button type="button" className="btn btn--secondary" onClick={() => void handleResend()}>{t('resendVerification')}</button>
          <button type="button" className="btn btn--primary" onClick={() => navigate(registeredRole === 'empresa' ? '/empresa' : '/talento', { replace: true })}>{t('continue')}</button>
        </div>
      </section>
    )
  }

  return (
    <section className="auth-card">
      <h1>{t('registerTitle')}</h1>

      <p className="muted">{t('registerSubtitle')}</p>

      <form onSubmit={handleSubmit} className="auth-form" noValidate>
        <fieldset className="role-selector">
          <legend>{t('accountType')}</legend>

          <label className="role-option">
            <input
              type="radio"
              name="role"
              value="talento"
              checked={role === 'talento'}
              onChange={() => setRole('talento')}
            />
            <span>{t('roleTalentOption')}</span>
          </label>

          <label className="role-option">
            <input
              type="radio"
              name="role"
              value="empresa"
              checked={role === 'empresa'}
              onChange={() => setRole('empresa')}
            />
            <span>{t('roleCompanyOption')}</span>
          </label>
        </fieldset>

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
          <span>{t('passwordHint')}</span>
          <input
            type="password"
            name="password"
            autoComplete="new-password"
            placeholder="************"
            minLength={12}
            maxLength={128}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>

        {activeError ? (
          <p className="form-error" role="alert">
            {activeError}
          </p>
        ) : null}

        <button type="submit" className="btn btn--primary btn--full" disabled={isLoading}>
          {isLoading ? t('registering') : t('registerButton')}
        </button>
      </form>

      <div className="auth-divider"><span>{t('or', { defaultValue: 'o' })}</span></div>
      <GoogleSignInButton text="signup_with" onCredential={async (credential, nonce) => {
        try {
          const assignedRole = await loginWithGoogle(credential, role, nonce)
          setRegisteredEmail(email.trim() || 'google-user')
          setRegisteredRole(assignedRole)
          navigate(assignedRole === 'empresa' ? '/empresa' : '/talento', { replace: true })
        } catch { /* error in context */ }
      }} />

      <p className="auth-footer">
        {t('haveAccount')} <Link to="/login">{t('loginLink')}</Link>
      </p>
    </section>
  )
}
