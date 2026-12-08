import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { confirmPasswordReset } from '../api/client'

export function ResetPasswordPage() {
  const { t } = useTranslation('auth')
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const [newPassword, setNewPassword] = useState('')
  const [status, setStatus] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setLoading(true); setError(null); setStatus(null)
    try {
      await confirmPasswordReset(token, newPassword)
      setStatus(t('resetDone'))
    } catch (err) {
      setError(err instanceof Error ? err.message : t('errors.generic'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="page page--narrow">
      <section className="card">
        <h1>{t('resetTitle')}</h1>
        <p className="muted">{t('resetSubtitle')}</p>
        <form className="form" onSubmit={onSubmit}>
          <label className="field">
            <span>{t('newPassword')}</span>
            <input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} minLength={12} maxLength={128} required />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          {status && <p className="success" role="status">{status}</p>}
          <button className="btn btn--primary" type="submit" disabled={loading || !token}>{loading ? t('sending') : t('confirmReset')}</button>
        </form>
        <p className="muted"><Link to="/login">{t('backToLogin')}</Link></p>
      </section>
    </main>
  )
}
