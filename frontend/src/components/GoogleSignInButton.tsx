import { useEffect, useRef } from 'react'
import { getGoogleChallenge } from '../api/client'

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: {
          initialize: (opts: Record<string, unknown>) => void
          renderButton: (el: HTMLElement, opts: Record<string, unknown>) => void
        }
      }
    }
  }
}

type Props = {
  onCredential: (credential: string, nonce: string) => void
  text?: 'signin_with' | 'signup_with'
}

const CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined

export function GoogleSignInButton({ onCredential, text = 'signin_with' }: Props) {
  const ref = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!CLIENT_ID || !ref.current) return
    const render = async () => {
      if (!window.google?.accounts?.id || !ref.current) return
      const { nonce } = await getGoogleChallenge()
      window.google.accounts.id.initialize({
        client_id: CLIENT_ID,
        nonce,
        callback: (response: { credential?: string }) => {
          if (response.credential) onCredential(response.credential, nonce)
        },
      })
      ref.current.innerHTML = ''
      window.google.accounts.id.renderButton(ref.current, { theme: 'outline', size: 'large', text, width: 320 })
    }
    if (window.google?.accounts?.id) { void render(); return }
    const script = document.createElement('script')
    script.src = 'https://accounts.google.com/gsi/client'
    script.async = true
    script.defer = true
    script.onload = () => { void render() }
    document.head.appendChild(script)
    return () => { script.onload = null }
  }, [onCredential, text])

  if (!CLIENT_ID) return null
  return <div ref={ref} style={{ marginTop: 12 }} />
}
