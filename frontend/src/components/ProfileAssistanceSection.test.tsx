// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { generateProfileAssistance } from '../api/agentAssist'
import { ProfileAssistanceSection } from './ProfileAssistanceSection'

vi.mock('../api/agentAssist', () => ({
  generateProfileAssistance: vi.fn(),
}))

const assistance = {
  suggestions: [
    {
      section: 'summary',
      suggestion: 'Añade un resumen profesional.',
      reason: 'Tu perfil todavía no incluye un resumen.',
    },
  ],
  cover_letter_draft: 'Hola, soy Ana Dev.',
  sources: ['profile'],
  disclaimer: 'Contenido generado a partir de datos declarados.',
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ProfileAssistanceSection (A-07)', () => {
  it('muestra sugerencias y permite editar el borrador', async () => {
    vi.mocked(generateProfileAssistance).mockResolvedValue(assistance)

    render(<ProfileAssistanceSection accessToken="test-token" />)

    fireEvent.click(
      screen.getByRole('button', { name: /generar sugerencias y borrador/i }),
    )

    expect(await screen.findByText('Añade un resumen profesional.')).toBeDefined()
    expect(screen.getByText('Tu perfil todavía no incluye un resumen.')).toBeDefined()

    const textarea = screen.getByRole('textbox')
    expect(textarea).toHaveValue('Hola, soy Ana Dev.')

    fireEvent.change(textarea, {
      target: { value: 'Carta editada por Ana.' },
    })

    expect(textarea).toHaveValue('Carta editada por Ana.')
    expect(
      screen.getByText(/no se envía ni se guarda automáticamente/i),
    ).toBeDefined()
    expect(generateProfileAssistance).toHaveBeenCalledWith('test-token')
  })

  it('muestra un error cuando falla la generación', async () => {
    vi.mocked(generateProfileAssistance).mockRejectedValue(
      new Error('Error de conexión'),
    )

    render(<ProfileAssistanceSection accessToken="test-token" />)

    fireEvent.click(
      screen.getByRole('button', { name: /generar sugerencias y borrador/i }),
    )

    expect(await screen.findByRole('alert')).toHaveTextContent('Error de conexión')
  })
})