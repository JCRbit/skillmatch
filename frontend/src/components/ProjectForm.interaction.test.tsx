// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { ProjectCreatePayload } from '../types/projects'
import { ProjectForm } from './ProjectForm'

afterEach(() => {
  cleanup()
})

function fillValidForm(container: HTMLElement) {
  fireEvent.change(container.querySelector('#project-name')!, {
    target: { value: '  Proyecto   SkillMatch  ' },
  })
  fireEvent.change(container.querySelector('#project-role')!, {
    target: { value: '  Backend Developer ' },
  })
  fireEvent.change(container.querySelector('#project-description')!, {
    target: { value: '  Construcción de una API REST.  ' },
  })
  fireEvent.change(container.querySelector('#project-stack')!, {
    target: { value: 'Python, FastAPI; python, SQL' },
  })
}

function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((res) => {
    resolve = res
  })
  return { promise, resolve }
}

describe('ProjectForm interactions', () => {
  it('valida los campos obligatorios y no envía datos inválidos', async () => {
    const onSubmit = vi.fn<(...args: [ProjectCreatePayload]) => Promise<void>>()
    const { container } = render(<ProjectForm onSubmit={onSubmit} />)

    fireEvent.click(within(container).getByRole('button', { name: 'Guardar proyecto' }))

    expect(container.querySelector('[role="alert"]')).not.toBeNull()
    expect(screen.getAllByText('Indica el nombre del proyecto.')).toHaveLength(2)
    expect(screen.getAllByText('Indica cuál fue tu rol en el proyecto.')).toHaveLength(2)
    expect(onSubmit).not.toHaveBeenCalled()

    expect(container.querySelector('#project-name')?.getAttribute('aria-invalid')).toBe('true')
    expect(container.querySelector('#project-role')?.getAttribute('aria-invalid')).toBe('true')
  })

  it('normaliza los campos y envía el payload esperado', async () => {
    const onSubmit = vi.fn<(...args: [ProjectCreatePayload]) => Promise<void>>()
      .mockResolvedValue(undefined)
    const { container } = render(<ProjectForm onSubmit={onSubmit} />)

    fillValidForm(container)
    fireEvent.click(within(container).getByRole('button', { name: 'Guardar proyecto' }))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledTimes(1)
    })

    const payload = onSubmit.mock.calls[0][0]
    expect(payload).toMatchObject({
      name: 'Proyecto SkillMatch',
      role: 'Backend Developer',
      description: 'Construcción de una API REST.',
      stack: ['Python', 'FastAPI', 'SQL'],
      source_type: 'manual',
      source_url: null,
    })
    expect(payload.project_date).toMatch(/^\d{4}-\d{2}-\d{2}$/)
  })

  it('conserva los datos y muestra el error si el servidor rechaza el proyecto', async () => {
    const onSubmit = vi.fn<(...args: [ProjectCreatePayload]) => Promise<void>>()
      .mockRejectedValue(new Error('No se pudo guardar en el servidor.'))
    const { container } = render(<ProjectForm onSubmit={onSubmit} />)

    fillValidForm(container)
    fireEvent.click(within(container).getByRole('button', { name: 'Guardar proyecto' }))

    expect(await screen.findByText('No se pudo guardar en el servidor.')).toBeTruthy()
    expect(container.querySelector<HTMLInputElement>('#project-name')?.value)
      .toBe('  Proyecto   SkillMatch  ')
    expect(container.querySelector<HTMLInputElement>('#project-role')?.value)
      .toBe('  Backend Developer ')
    expect(container.querySelector<HTMLTextAreaElement>('#project-description')?.value)
      .toBe('  Construcción de una API REST.  ')
    expect(container.querySelector<HTMLInputElement>('#project-stack')?.value)
      .toBe('Python, FastAPI; python, SQL')
  })

  it('limpia el formulario después de guardar correctamente', async () => {
    const onSubmit = vi.fn<(...args: [ProjectCreatePayload]) => Promise<void>>()
      .mockResolvedValue(undefined)
    const { container } = render(<ProjectForm onSubmit={onSubmit} />)

    fillValidForm(container)
    fireEvent.click(within(container).getByRole('button', { name: 'Guardar proyecto' }))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledTimes(1)
      expect(container.querySelector<HTMLInputElement>('#project-name')?.value).toBe('')
    })

    expect(container.querySelector<HTMLInputElement>('#project-role')?.value).toBe('')
    expect(container.querySelector<HTMLTextAreaElement>('#project-description')?.value).toBe('')
    expect(container.querySelector<HTMLInputElement>('#project-stack')?.value).toBe('')
    expect(within(container).getByRole('button', { name: 'Guardar proyecto' })).toBeTruthy()
  })

  it('impide envíos duplicados mientras la petición sigue pendiente', async () => {
    const request = deferred<void>()
    const onSubmit = vi.fn<(...args: [ProjectCreatePayload]) => Promise<void>>()
      .mockReturnValue(request.promise)
    const { container } = render(<ProjectForm onSubmit={onSubmit} />)

    fillValidForm(container)
    fireEvent.click(within(container).getByRole('button', { name: 'Guardar proyecto' }))

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledTimes(1)
    })

    expect(within(container).getByRole('button', { name: 'Guardando…' }).hasAttribute('disabled')).toBe(true)

    const controlIds = [
      '#project-name',
      '#project-role',
      '#project-description',
      '#project-stack',
      '#project-source-type',
      '#project-source-url',
      '#project-date',
    ]

    for (const id of controlIds) {
      expect((container.querySelector(id) as HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement).disabled).toBe(true)
    }

    fireEvent.submit(container.querySelector('form')!)

    expect(onSubmit).toHaveBeenCalledTimes(1)

    request.resolve()
    await waitFor(() => {
      expect(within(container).getByRole('button', { name: 'Guardar proyecto' })).toBeTruthy()
    })

    for (const id of controlIds) {
      expect((container.querySelector(id) as HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement).disabled).toBe(false)
    }
  })
})
