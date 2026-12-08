import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { confirmEmailVerification } from '../api/client'

export function VerifyEmailPage() {
  const { t } = useTranslation('auth')
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const [status, setStatus] = useState<'loading' | 'ok' | 'error'>(token ? 'loading' : 'error')

  useEffect(() => {
    if (!token) return
    let mounted = true
    confirmEmailVerification(token)
      .then(() => { if (mounted) setStatus('ok') })
      .catch(() => { if (mounted) setStatus('error') })
    return () => { mounted = false }
  }, [token])

  return (
    <main className="page page--narrow">
      <section className="card">
        <h1>{t('verifyTitle')}</h1>
        <p className="muted">{t('verifySubtitle')}</p>
        {status === 'loading' && <p className="muted">{t('sending')}</p>}
        {status === 'ok' && <p className="success" role="status">{t('verifySuccess')}</p>}
        {status === 'error' && <p className="error" role="alert">{t('verifyError')}</p>}
        <p className="muted"><Link to="/login">{t('backToLogin')}</Link></p>
      </section>
    </main>
  )
}
