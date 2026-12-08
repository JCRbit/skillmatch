import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { requestPasswordReset } from '../api/client'

export function ForgotPasswordPage() {
  const { t } = useTranslation('auth')
  const [email, setEmail] = useState('')
  const [status, setStatus] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setLoading(true); setError(null); setStatus(null)
    try {
      await requestPasswordReset(email)
      setStatus(t('resetSent'))
    } catch (err) {
      setError(err instanceof Error ? err.message : t('errors.generic'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="page page--narrow">
      <section className="card">
        <h1>{t('forgotTitle')}</h1>
        <p className="muted">{t('forgotSubtitle')}</p>
        <form className="form" onSubmit={onSubmit}>
          <label className="field">
            <span>{t('email')}</span>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          {status && <p className="success" role="status">{status}</p>}
          <button className="btn btn--primary" type="submit" disabled={loading}>{loading ? t('sending') : t('sendResetLink')}</button>
        </form>
        <p className="muted"><Link to="/login">{t('backToLogin')}</Link></p>
      </section>
    </main>
  )
}
