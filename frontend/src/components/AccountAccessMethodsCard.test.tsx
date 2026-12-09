import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi, beforeEach } from 'vitest'

vi.mock('../api/client', () => ({
  getLinkedProviders: vi.fn(),
  linkGoogleAccount: vi.fn(),
  setOrChangePassword: vi.fn(),
}))
vi.mock('../context/useAuth', () => ({
  useAuth: () => ({ session: { accessToken: 'tok-1', role: 'talento', user: { id: 1, email: 'a@b.test' } } }),
}))
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k }),
}))
vi.mock('./GoogleSignInButton', () => ({
  GoogleSignInButton: ({ onCredential }: { onCredential: (c: string, n: string) => void }) => (
    <button onClick={() => onCredential('cred-1', 'nonce-1')}>mock-google</button>
  ),
}))

import { AccountAccessMethodsCard } from './AccountAccessMethodsCard'
import { getLinkedProviders, linkGoogleAccount } from '../api/client'

describe('AccountAccessMethodsCard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('shows not linked and links Google explicitly', async () => {
    vi.mocked(getLinkedProviders).mockResolvedValue({ google_linked: false, password_configured: true })
    vi.mocked(linkGoogleAccount).mockResolvedValueOnce({ message: 'ok' })

    render(<AccountAccessMethodsCard />)
    expect(await screen.findByText('link.googleNotLinked')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'mock-google' }))

    await waitFor(() => {
      expect(linkGoogleAccount).toHaveBeenCalledWith('cred-1', 'nonce-1', 'tok-1')
    })
    expect(await screen.findByText('link.success')).toBeInTheDocument()
  })

  it('shows linked state', async () => {
    vi.mocked(getLinkedProviders).mockResolvedValue({ google_linked: true, password_configured: true })
    render(<AccountAccessMethodsCard />)
    expect(await screen.findByText('link.googleLinked')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'mock-google' })).not.toBeInTheDocument()
  })

  it('shows error on conflict', async () => {
    vi.mocked(getLinkedProviders).mockResolvedValue({ google_linked: false, password_configured: true })
    vi.mocked(linkGoogleAccount).mockRejectedValueOnce(new Error('conflict'))
    render(<AccountAccessMethodsCard />)
    await screen.findByText('link.googleNotLinked')
    await userEvent.click(screen.getByRole('button', { name: 'mock-google' }))
    expect(await screen.findByText('conflict')).toBeInTheDocument()
  })

  it('es locale keeps accented auth strings (UTF-8)', async () => {
    const es = (await import('../i18n/locales/es/auth.json')).default as {
      forgotPassword: string
      googleConflictForgot: string
      link: {
        title: string
        passwordMethod: string
        addPasswordHint: string
        linkHint: string
        currentPassword: string
        newPassword: string
        googleNotLinked: string
      }
    }
    expect(es.link.title).toBe('M\u00e9todos de acceso')
    expect(es.link.passwordMethod).toBe('Email y contrase\u00f1a')
    expect(es.link.addPasswordHint).toContain('A\u00f1ade una contrase\u00f1a')
    expect(es.link.addPasswordHint).toContain('sesi\u00f3n actual')
    expect(es.link.linkHint).toContain('expl\u00edcita')
    expect(es.link.linkHint).toContain('vincular\u00e1')
    expect(es.link.currentPassword).toBe('Contrase\u00f1a actual')
    expect(es.link.newPassword).toBe('Nueva contrase\u00f1a')
    expect(es.link.googleNotLinked).toContain('est\u00e1 vinculado')
    expect(es.forgotPassword).toBe('\u00bfOlvidaste tu contrase\u00f1a?')
  })
})
