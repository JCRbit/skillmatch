// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { VacancyRagChat } from './VacancyRagChat'

const ask = vi.hoisted(() => vi.fn())
vi.mock('../api/rag', () => ({ askAboutVacancy: ask }))

describe('VacancyRagChat', () => {
  afterEach(() => cleanup())
  beforeEach(() => ask.mockReset())

  it('sends a question and displays the grounded answer with its source', async () => {
    ask.mockResolvedValue({
      answer: 'Python y FastAPI son competencias esenciales.',
      grounded: true,
      citations: [{ source_id: 'vacancy:10', source_title: 'Vacante: Backend Junior', chunk_id: 'vacancy:10' }],
    })
    render(<VacancyRagChat vacancyId={10} accessToken="token" />)

    fireEvent.change(screen.getByLabelText('Tu pregunta'), {
      target: { value: '¿Qué competencias esenciales se requieren?' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Preguntar' }))

    expect(await screen.findByText('Python y FastAPI son competencias esenciales.')).toBeDefined()
    expect(screen.getByText('Vacante: Backend Junior')).toBeDefined()
    expect(ask).toHaveBeenCalledWith(
      10,
      '¿Qué competencias esenciales se requieren?',
      'token',
    )
  })

  it('shows an explicit no-knowledge answer without inventing a source', async () => {
    ask.mockResolvedValue({
      answer: 'No lo sé con la información autorizada disponible.',
      grounded: false,
      citations: [],
    })
    render(<VacancyRagChat vacancyId={10} accessToken="token" />)
    fireEvent.change(screen.getByLabelText('Tu pregunta'), { target: { value: '¿Cuál es la oficina?' } })
    fireEvent.click(screen.getByRole('button', { name: 'Preguntar' }))

    expect(await screen.findByText('No lo sé con la información autorizada disponible.')).toBeDefined()
    expect(screen.queryByText('Fuentes')).toBeNull()
  })

  it('keeps the question and reports an error when the request fails', async () => {
    const failingAsk = vi.fn(async () => {
      throw new Error('No se pudo consultar la vacante.')
    })
    render(<VacancyRagChat vacancyId={10} accessToken="token" ask={failingAsk} />)
    const input = screen.getByLabelText('Tu pregunta')
    fireEvent.change(input, { target: { value: '¿Qué competencias?' } })
    fireEvent.click(screen.getByRole('button', { name: 'Preguntar' }))

    expect(await screen.findByRole('alert')).toBeDefined()
    await waitFor(() => expect(input).toHaveValue('¿Qué competencias?'))
  })

  it('requires an authenticated candidate session', () => {
    render(<VacancyRagChat vacancyId={10} />)
    expect(screen.getByRole('button', { name: 'Preguntar' })).toBeDisabled()
    expect(screen.getByRole('alert').textContent).toContain('Inicia sesión')
  })
})
