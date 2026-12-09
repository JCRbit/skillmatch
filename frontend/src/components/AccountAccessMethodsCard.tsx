import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { getLinkedProviders, linkGoogleAccount, setOrChangePassword } from '../api/client'
import { useAuth } from '../context/useAuth'
import { GoogleSignInButton } from './GoogleSignInButton'

type Status = 'idle' | 'loading' | 'ready' | 'saving' | 'success' | 'error'

export function AccountAccessMethodsCard() {
  const { t } = useTranslation('auth')
  const { session } = useAuth()
  const [googleLinked, setGoogleLinked] = useState<boolean | null>(null)
  const [passwordConfigured, setPasswordConfigured] = useState<boolean | null>(null)
  const [status, setStatus] = useState<Status>('loading')
  const [message, setMessage] = useState<string | null>(null)
  const [pwMessage, setPwMessage] = useState<string | null>(null)
  const [pwStatus, setPwStatus] = useState<Status>('idle')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  const load = useCallback(async (token: string) => {
    setStatus('loading')
    setMessage(null)
    try {
      const res = await getLinkedProviders(token)
      setGoogleLinked(res.google_linked)
      setPasswordConfigured(Boolean(res.password_configured))
      setStatus('ready')
    } catch (err) {
      setStatus('error')
      setMessage(err instanceof Error ? err.message : t('link.loadError'))
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps -- t is stable in i18next
  }, [])

  useEffect(() => {
    if (!session?.accessToken) return
    // eslint-disable-next-line react-hooks/set-state-in-effect -- intentional initial fetch on mount/token change
    void load(session.accessToken)
  }, [load, session?.accessToken])

  const handleCredential = async (credential: string, nonce: string) => {
    if (!session?.accessToken) return
    setStatus('saving')
    setMessage(null)
    try {
      await linkGoogleAccount(credential, nonce, session.accessToken)
      setGoogleLinked(true)
      setStatus('success')
      setMessage(t('link.success'))
    } catch (err) {
      setStatus('error')
      setMessage(err instanceof Error ? err.message : t('link.error'))
    }
  }

  const handlePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!session?.accessToken) return
    setPwMessage(null)
    if (newPassword.length < 12 || newPassword.length > 128) {
      setPwStatus('error')
      setPwMessage(t('invalidPasswordLength'))
      return
    }
    if (newPassword !== confirmPassword) {
      setPwStatus('error')
      setPwMessage(t('passwordMismatch'))
      return
    }
    setPwStatus('saving')
    try {
      await setOrChangePassword(session.accessToken, {
        ...(passwordConfigured ? { current_password: currentPassword } : {}),
        new_password: newPassword,
      })
      setPwStatus('success')
      setPwMessage(passwordConfigured ? t('link.passwordChanged') : t('link.passwordSet'))
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setPasswordConfigured(true)
    } catch (err) {
      setPwStatus('error')
      setPwMessage(err instanceof Error ? err.message : t('link.passwordError'))
    }
  }

  return (
    <section className="profile-section" aria-labelledby="access-methods-title">
      <div className="section-header">
        <div>
          <h3 id="access-methods-title" style={{ margin: 0 }}>{t('link.title')}</h3>
          <p className="muted small" style={{ marginTop: 8 }}>{t('link.description')}</p>
        </div>
      </div>

      <div className="info-card" style={{ marginTop: 12 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'flex-start', flexWrap: 'wrap' }}>
          <div>
            <strong>{t('link.passwordMethod')}</strong>
            <p className="muted small" style={{ margin: '4px 0 0' }}>
              {status === 'loading' ? t('link.loading') : passwordConfigured ? t('link.passwordConfigured') : t('link.passwordNotConfigured')}
            </p>
          </div>
          <span className={`status-pill ${passwordConfigured ? 'status-pill--ok' : ''}`}>
            {passwordConfigured ? t('link.configured') : t('link.notConfigured')}
          </span>
        </div>

        {status !== 'loading' ? (
          <form onSubmit={handlePasswordSubmit} className="auth-form" style={{ marginTop: 12 }}>
            {passwordConfigured ? (
              <label className="field">
                <span>{t('link.currentPassword')}</span>
                <input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} autoComplete="current-password" />
              </label>
            ) : (
              <p className="muted small" style={{ margin: '0 0 4px' }}>{t('link.addPasswordHint')}</p>
            )}
            <label className="field">
              <span>{t('link.newPassword')}</span>
              <input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} autoComplete="new-password" minLength={12} maxLength={128} required />
            </label>
            <label className="field">
              <span>{t('link.confirmPassword')}</span>
              <input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} autoComplete="new-password" minLength={12} maxLength={128} required />
            </label>
            <div className="hero-actions" style={{ marginTop: 4 }}>
              <button type="submit" className="btn btn--primary" disabled={pwStatus === 'saving'}>
                {pwStatus === 'saving' ? t('sending') : (passwordConfigured ? t('link.changePassword') : t('link.setPassword'))}
              </button>
            </div>
            {pwMessage ? <p className={pwStatus === 'success' ? 'form-success' : 'form-error'} role="status">{pwMessage}</p> : null}
          </form>
        ) : null}
      </div>

      <div className="info-card" style={{ marginTop: 12 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'flex-start', flexWrap: 'wrap' }}>
          <div>
            <strong>Google</strong>
            <p className="muted small" style={{ margin: '4px 0 0' }}>
              {status === 'loading' ? t('link.loading') : googleLinked ? t('link.googleLinked') : t('link.googleNotLinked')}
            </p>
          </div>
          <span className={`status-pill ${googleLinked ? 'status-pill--ok' : ''}`}>
            {googleLinked ? t('link.linked') : t('link.notLinked')}
          </span>
        </div>

        {!googleLinked && status !== 'loading' ? (
          <div style={{ marginTop: 12 }}>
            <p className="muted small" style={{ marginBottom: 10 }}>{t('link.linkHint')}</p>
            <GoogleSignInButton onCredential={handleCredential} text="signin_with" />
            {!import.meta.env.VITE_GOOGLE_CLIENT_ID ? (
              <p className="muted small" style={{ marginTop: 8 }}>{t('googleNotConfigured')}</p>
            ) : null}
          </div>
        ) : null}

        {message ? (
          <p className={status === 'success' ? 'form-success' : 'form-error'} role="status" style={{ marginTop: 12 }}>
            {message}
          </p>
        ) : null}

        {status === 'error' ? (
          <div className="hero-actions" style={{ marginTop: 8 }}>
            <button type="button" className="btn btn--secondary" onClick={() => { if (session?.accessToken) void load(session.accessToken) }}>
              {t('link.retry')}
            </button>
          </div>
        ) : null}
      </div>
    </section>
  )
}
