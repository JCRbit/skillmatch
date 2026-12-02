// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { ApiError } from '../api/http'
import { listEvidences, reviewEvidence } from '../api/projects'
import type { Evidence, Project } from '../types/projects'
import { EvidenceReviewPanel } from './EvidenceReviewPanel'

vi.mock('../api/projects', () => ({
  listEvidences: vi.fn(),
  reviewEvidence: vi.fn(),
  listEvidenceAudit: vi.fn(),
}))

vi.mock('./EvidenceAuditTrail', () => ({
  EvidenceAuditTrail: () => null,
}))

const mockedListEvidences = vi.mocked(listEvidences)
const mockedReviewEvidence = vi.mocked(reviewEvidence)

const project: Project = {
  id: 10,
  name: 'Proyecto de prueba',
  description: 'Proyecto utilizado en las pruebas.',
  role: 'Desarrollador',
  stack: ['Java'],
  source_type: 'manual',
  source_url: null,
  project_date: '2026-11-20',
  created_at: '2026-11-20T10:00:00Z',
  updated_at: '2026-11-20T10:00:00Z',
}

function evidence(overrides: Partial<Evidence> = {}): Evidence {
  return {
    id: 1,
    canonical_id: 'java',
    skill_label: 'Programación con Java',
    matched_term: 'Java',
    source: 'stack',
    status: 'proposed',
    note: null,
    created_at: '2026-11-20T10:00:00Z',
    updated_at: '2026-11-20T10:00:00Z',
    ...overrides,
  }
}

function renderPanel(onUnauthorized = vi.fn()) {
  return render(
    <EvidenceReviewPanel
      project={project}
      accessToken="test-token"
      onUnauthorized={onUnauthorized}
    />,
  )
}

function deferred<T>() {
  let resolve!: (value: T) => void
  let reject!: (reason?: unknown) => void

  const promise = new Promise<T>((res, rej) => {
    resolve = res
    reject = rej
  })

  return { promise, resolve, reject }
}

describe('EvidenceReviewPanel', () => {
  beforeEach(() => {
    vi.resetAllMocks()
  })

  afterEach(() => {
    cleanup()
  })

  it('carga y muestra las evidencias del proyecto', async () => {
    mockedListEvidences.mockResolvedValue([evidence()])

    renderPanel()

    expect(screen.getByText('Cargando evidencias…')).toBeTruthy()

    expect(
      await screen.findByText('Programación con Java'),
    ).toBeTruthy()

    expect(mockedListEvidences).toHaveBeenCalledWith('test-token', 10)
    expect(screen.getByText('1 señal pendiente de revisar.')).toBeTruthy()
  })

  it('muestra el estado vacío cuando no hay evidencias', async () => {
    mockedListEvidences.mockResolvedValue([])

    renderPanel()

    expect(
      await screen.findByText(/No hemos detectado competencias/),
    ).toBeTruthy()
  })

  it('permite reintentar la carga después de un error', async () => {
    mockedListEvidences
      .mockRejectedValueOnce(new Error('Error temporal de carga'))
      .mockResolvedValueOnce([evidence()])

    renderPanel()

    expect(await screen.findByText('Error temporal de carga')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))

    expect(
      await screen.findByText('Programación con Java'),
    ).toBeTruthy()

    expect(mockedListEvidences).toHaveBeenCalledTimes(2)
  })

  it('confirma una evidencia y actualiza su estado', async () => {
    const proposed = evidence()
    const confirmed = evidence({
      status: 'confirmed',
      updated_at: '2026-11-28T10:00:00Z',
    })

    mockedListEvidences.mockResolvedValue([proposed])
    mockedReviewEvidence.mockResolvedValue(confirmed)

    renderPanel()

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Confirmar Programación con Java',
      }),
    )

    await waitFor(() => {
      expect(mockedReviewEvidence).toHaveBeenCalledWith(
        'test-token',
        10,
        1,
        { action: 'confirm' },
      )
    })

    expect(await screen.findByText('Confirmada')).toBeTruthy()
    expect(screen.getByText('Señal confirmada.')).toBeTruthy()
    expect(
      screen.queryByRole('button', {
        name: 'Confirmar Programación con Java',
      }),
    ).toBeNull()
  })

  it('retira una evidencia y la muestra en el grupo de retiradas', async () => {
    mockedListEvidences.mockResolvedValue([evidence()])
    mockedReviewEvidence.mockResolvedValue(
      evidence({
        status: 'withdrawn',
        updated_at: '2026-11-28T10:00:00Z',
      }),
    )

    renderPanel()

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Retirar Programación con Java',
      }),
    )

    expect(
      await screen.findByText('Señal retirada. Puedes restaurarla desde «Retiradas».'),
    ).toBeTruthy()

    expect(screen.getByText('Retiradas (1)')).toBeTruthy()
    expect(screen.getByText('Retirada')).toBeTruthy()
  })

  it('envía la corrección elegida y actualiza la evidencia', async () => {
    mockedListEvidences.mockResolvedValue([evidence()])

    mockedReviewEvidence.mockResolvedValue(
      evidence({
        canonical_id: 'javascript',
        skill_label: 'JavaScript',
        matched_term: 'JavaScript',
        status: 'corrected',
        note: 'Experiencia con JavaScript',
        updated_at: '2026-11-28T10:00:00Z',
      }),
    )

    renderPanel()

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Corregir Programación con Java',
      }),
    )

    fireEvent.change(screen.getByLabelText('Competencia correcta'), {
      target: { value: 'javascript' },
    })

    fireEvent.change(screen.getByLabelText('Término detectado'), {
      target: { value: 'JavaScript' },
    })

    fireEvent.change(screen.getByLabelText('Nota (opcional)'), {
      target: { value: 'Experiencia con JavaScript' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: 'Guardar corrección' }),
    )

    await waitFor(() => {
      expect(mockedReviewEvidence).toHaveBeenCalledWith(
        'test-token',
        10,
        1,
        {
          action: 'correct',
          canonical_id: 'javascript',
          matched_term: 'JavaScript',
          note: 'Experiencia con JavaScript',
        },
      )
    })

    expect(await screen.findByText('JavaScript')).toBeTruthy()
    expect(screen.getByText('Corrección guardada.')).toBeTruthy()
  })

  it('muestra el conflicto 409 y conserva la evidencia original', async () => {
    mockedListEvidences.mockResolvedValue([evidence()])
    mockedReviewEvidence.mockRejectedValue(
      new ApiError(
        'La acción entra en conflicto con el estado actual. Recarga e inténtalo de nuevo.',
        409,
        'evidence_invalid_transition',
      ),
    )

    renderPanel()

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Confirmar Programación con Java',
      }),
    )

    expect(
      await screen.findByText(
        'La acción entra en conflicto con el estado actual. Recarga e inténtalo de nuevo.',
      ),
    ).toBeTruthy()

    expect(screen.getByText('Pendiente de revisar')).toBeTruthy()
    expect(
      screen.getByRole('button', {
        name: 'Confirmar Programación con Java',
      }),
    ).toBeTruthy()
  })

  it('notifica la expiración de sesión al recibir 401 al cargar', async () => {
    const onUnauthorized = vi.fn()

    mockedListEvidences.mockRejectedValue(
      new ApiError('Tu sesión ha caducado.', 401),
    )

    renderPanel(onUnauthorized)

    await waitFor(() => {
      expect(onUnauthorized).toHaveBeenCalledTimes(1)
    })
  })

  it('notifica la expiración de sesión al revisar una evidencia', async () => {
    const onUnauthorized = vi.fn()

    mockedListEvidences.mockResolvedValue([evidence()])
    mockedReviewEvidence.mockRejectedValue(
      new ApiError('Tu sesión ha caducado.', 401),
    )

    renderPanel(onUnauthorized)

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Confirmar Programación con Java',
      }),
    )

    await waitFor(() => {
      expect(onUnauthorized).toHaveBeenCalledTimes(1)
    })
  })

  it('impide dos peticiones simultáneas para la misma evidencia', async () => {
    const request = deferred<Evidence>()

    mockedListEvidences.mockResolvedValue([evidence()])
    mockedReviewEvidence.mockReturnValue(request.promise)

    renderPanel()

    const confirmButton = await screen.findByRole('button', {
      name: 'Confirmar Programación con Java',
    })

    fireEvent.click(confirmButton)
    fireEvent.click(confirmButton)

    expect(mockedReviewEvidence).toHaveBeenCalledTimes(1)

    request.resolve(
      evidence({
        status: 'confirmed',
        updated_at: '2026-11-28T10:00:00Z',
      }),
    )

    expect(await screen.findByText('Confirmada')).toBeTruthy()
  })
})
