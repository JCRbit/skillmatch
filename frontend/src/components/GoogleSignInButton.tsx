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
  onCredential: (credential: string, nonce: string) => void | Promise<void>
  text?: 'signin_with' | 'signup_with'
}

const CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined
let googleScriptPromise: Promise<void> | null = null

function loadGoogleScript(): Promise<void> {
  if (window.google?.accounts?.id) return Promise.resolve()
  if (googleScriptPromise) return googleScriptPromise
  googleScriptPromise = new Promise((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>('script[data-google-gsi="true"]')
    if (existing) {
      existing.addEventListener('load', () => resolve(), { once: true })
      existing.addEventListener('error', () => reject(new Error('Google script failed')), { once: true })
      return
    }
    const script = document.createElement('script')
    script.src = 'https://accounts.google.com/gsi/client'
    script.async = true
    script.defer = true
    script.dataset.googleGsi = 'true'
    script.onload = () => resolve()
    script.onerror = () => reject(new Error('Google script failed'))
    document.head.appendChild(script)
  })
  return googleScriptPromise
}

export function GoogleSignInButton({ onCredential, text = 'signin_with' }: Props) {
  const ref = useRef<HTMLDivElement | null>(null)
  const onCredentialRef = useRef(onCredential)

  useEffect(() => {
    onCredentialRef.current = onCredential
  }, [onCredential])

  useEffect(() => {
    if (!CLIENT_ID || !ref.current) return
    let cancelled = false
    const render = async () => {
      try {
        await loadGoogleScript()
        if (cancelled || !window.google?.accounts?.id || !ref.current) return
        const { nonce } = await getGoogleChallenge()
        if (cancelled || !ref.current) return
        window.google.accounts.id.initialize({
          client_id: CLIENT_ID,
          nonce,
          callback: (response: { credential?: string }) => {
            if (response.credential) void onCredentialRef.current(response.credential, nonce)
          },
        })
        ref.current.innerHTML = ''
        window.google.accounts.id.renderButton(ref.current, { theme: 'outline', size: 'large', text, width: 320 })
      } catch {
        // Google script unavailable; button stays hidden/unavailable.
      }
    }
    void render()
    return () => { cancelled = true }
  }, [text])

  if (!CLIENT_ID) return null
  return <div ref={ref} style={{ marginTop: 12 }} />
}
