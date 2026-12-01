// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '../api/http'
import { listEvidenceAudit } from '../api/projects'
import type { EvidenceAuditEntry } from '../types/projects'
import { EvidenceAuditTrail } from './EvidenceAuditTrail'

vi.mock('../api/projects', () => ({
  listEvidenceAudit: vi.fn(),
}))

const mockedListAudit = vi.mocked(listEvidenceAudit)

const auditEntry = {
  action: 'correct',
  from_status: 'proposed',
  to_status: 'corrected',
  before: {
    canonical_id: 'java',
    skill_label: 'Programación con Java',
    matched_term: 'Java',
    note_present: true,
    note: 'TEXTO_PRIVADO_NOTA_ANTES_7f31',
    private_comment: 'NOTA_CONFIDENCIAL_ANTES_9a42',
  },
  after: {
    canonical_id: 'javascript',
    skill_label: 'JavaScript',
    matched_term: 'JavaScript moderno',
    note_present: false,
    note: 'TEXTO_PRIVADO_NOTA_DESPUES_8c52',
    private_comment: 'NOTA_CONFIDENCIAL_DESPUES_3d61',
  },
  created_at: '2026-11-28T10:30:00Z',
} as EvidenceAuditEntry

function renderAudit(onUnauthorized = vi.fn()) {
  return {
    onUnauthorized,
    ...render(
      <EvidenceAuditTrail
        accessToken="test-token"
        projectId={7}
        evidenceId={3}
        onUnauthorized={onUnauthorized}
      />,
    ),
  }
}

beforeEach(() => {
  vi.resetAllMocks()
})

afterEach(() => {
  cleanup()
})

describe('EvidenceAuditTrail', () => {
  it('carga el historial solo cuando se despliega', async () => {
    mockedListAudit.mockResolvedValue([])

    renderAudit()

    expect(mockedListAudit).not.toHaveBeenCalled()

    fireEvent.click(screen.getByText('Historial de revisiones'))

    await waitFor(() => {
      expect(mockedListAudit).toHaveBeenCalledWith('test-token', 7, 3)
    })

    expect(
      await screen.findByText('Todavía no hay revisiones registradas.'),
    ).toBeTruthy()
  })

  it('muestra las transiciones y los cambios sin revelar el texto de las notas', async () => {
    mockedListAudit.mockResolvedValue([auditEntry])

    renderAudit()

    fireEvent.click(screen.getByText('Historial de revisiones'))

    expect(await screen.findByText('Corrección')).toBeTruthy()
    expect(
      screen.getByText('Pendiente de revisar → Corregida'),
    ).toBeTruthy()
    expect(
      screen.getByText('Identificador de competencia: java → javascript'),
    ).toBeTruthy()
    expect(
      screen.getByText('Competencia: Programación con Java → JavaScript'),
    ).toBeTruthy()
    expect(
      screen.getByText('Término detectado: Java → JavaScript moderno'),
    ).toBeTruthy()
    expect(screen.getByText('Se eliminó la nota')).toBeTruthy()

    expect(document.body.textContent).not.toContain('TEXTO_PRIVADO_NOTA_ANTES_7f31')
    expect(document.body.textContent).not.toContain('NOTA_CONFIDENCIAL_ANTES_9a42')
    expect(document.body.textContent).not.toContain('TEXTO_PRIVADO_NOTA_DESPUES_8c52')
    expect(document.body.textContent).not.toContain('NOTA_CONFIDENCIAL_DESPUES_3d61')
  })

  it('muestra el error y permite reintentar', async () => {
    mockedListAudit
      .mockRejectedValueOnce(new Error('Error temporal de red'))
      .mockResolvedValueOnce([])

    renderAudit()

    fireEvent.click(screen.getByText('Historial de revisiones'))

    const alert = await screen.findByRole('alert')
    expect(alert.textContent).toContain('Error temporal de red')

    fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }))

    expect(
      await screen.findByText('Todavía no hay revisiones registradas.'),
    ).toBeTruthy()

    expect(mockedListAudit).toHaveBeenCalledTimes(2)
  })

  it('notifica cuando la sesión ha caducado', async () => {
    mockedListAudit.mockRejectedValue(
      new ApiError('Tu sesión ha caducado.', 401),
    )

    const onUnauthorized = vi.fn()
    renderAudit(onUnauthorized)

    fireEvent.click(screen.getByText('Historial de revisiones'))

    await waitFor(() => {
      expect(onUnauthorized).toHaveBeenCalledOnce()
    })
  })
})
