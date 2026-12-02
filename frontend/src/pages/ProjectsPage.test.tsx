import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { App } from '../App'
import { AuthProvider } from '../context/AuthProvider'
import type { AuthSession } from '../types/auth'
import { getRoleFallbackPath } from '../utils/routeFallback'

function renderAt(path: string, session: AuthSession | null): string {
  return renderToStaticMarkup(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider initialSession={session}>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
}

const talento: AuthSession = {
  accessToken: 'token-de-prueba',
  tokenType: 'bearer',
  email: 'ana@talento.es',
  role: 'talento',
}

describe('ruta /talento/proyectos', () => {
  it('muestra la página a una persona con rol talento', () => {
    const html = renderAt('/talento/proyectos', talento)

    expect(html).toContain('Mis proyectos y evidencias')
    expect(html).toContain('Añadir un proyecto')
  })

  it('no renderiza proyectos si no hay sesión', () => {
    const html = renderAt('/talento/proyectos', null)

    expect(html).not.toContain('Mis proyectos y evidencias')
    expect(html).not.toContain('Añadir un proyecto')
  })

  it('bloquea a una cuenta empresa y determina su destino de redirección', () => {
    const html = renderAt('/talento/proyectos', {
      ...talento,
      email: 'rr@empresa.es',
      role: 'empresa',
    })

    expect(getRoleFallbackPath('empresa')).toBe('/empresa')
    expect(html).not.toContain('Mis proyectos y evidencias')
    expect(html).not.toContain('Añadir un proyecto')
  })

  it('el panel de talento enlaza a la página de proyectos', () => {
    const html = renderAt('/talento', talento)

    expect(html).toContain('href="/talento/proyectos"')
  })
})
