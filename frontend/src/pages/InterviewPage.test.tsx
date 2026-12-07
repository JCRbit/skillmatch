// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import {
  generateInterviewFeedback,
  prepareInterview,
  reviewInterviewFeedback,
} from '../api/interviews'
import type { InterviewPrepared, InterviewResult } from '../api/interviews'
import { InterviewPage } from './InterviewPage'
import { AuthProvider } from '../context/AuthProvider'
import type { AuthSession } from '../types/auth'


vi.mock('../api/interviews', () => ({
  prepareInterview: vi.fn(),
  generateInterviewFeedback: vi.fn(),
  reviewInterviewFeedback: vi.fn(),
}))

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

const session: AuthSession = {
  accessToken: 'test-token',
  tokenType: 'bearer',
  email: 'talento@example.com',
  role: 'talento',
  userId: 1,
}

function renderInterviewPage() {
  return render(
    <MemoryRouter>
      <AuthProvider initialSession={session}>
        <InterviewPage />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('InterviewPage', () => {
  it('renders the interview preparation screen', () => {
    renderInterviewPage()

    expect(screen.getByRole('heading', { name: 'Entrevista de competencias' })).toBeTruthy()
    expect(screen.getByLabelText('Perfil profesional')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Preparar preguntas' })).toBeTruthy()
  })

  it('prepares questions for the selected role', async () => {
    const prepared: InterviewPrepared = {
      role_id: 'backend',
      profile_version: 1,
      taxonomy_version: 1,
      questions: [
        {
          question_id: 'backend:0',
          text: '¿Cómo diseñarías una API REST?',
          skill: 'api_design',
          source: 'role_profile',
        },
      ],
    }

    vi.mocked(prepareInterview).mockResolvedValue(prepared)

    renderInterviewPage()

    fireEvent.click(screen.getByRole('button', { name: 'Preparar preguntas' }))

    expect(await screen.findByRole('textbox')).toBeTruthy()
    expect(prepareInterview).toHaveBeenCalledWith('test-token', { role_id: 'backend' })
  })

  it('generates and displays feedback from the answers', async () => {
    const prepared: InterviewPrepared = {
      role_id: 'backend',
      profile_version: 1,
      taxonomy_version: 1,
      questions: [
        {
          question_id: 'backend:0',
          text: '¿Cómo diseñarías una API REST?',
          skill: 'api_design',
          source: 'role_profile',
        },
      ],
    }

    const result: InterviewResult = {
      ...prepared,
      feedback: {
        claims: [
          {
            kind: 'claim',
            text: 'El candidato afirma que ha trabajado con APIs.',
            skill: 'api_design',
            evidence: 'He desarrollado una API REST para un proyecto.',
            verified: false,
          },
        ],
        suggestions: [],
        covered_skills: ['api_design'],
        uncovered_skills: [],
        sources: ['role_profile'],
      },
      reviewed: false,
      result_accepted: false,
      incidents: [],
    }

    vi.mocked(prepareInterview).mockResolvedValue(prepared)
    vi.mocked(generateInterviewFeedback).mockResolvedValue(result)

    renderInterviewPage()

    fireEvent.click(screen.getByRole('button', { name: 'Preparar preguntas' }))

    const answer = await screen.findByRole('textbox')
    fireEvent.change(answer, {
      target: { value: 'He desarrollado una API REST para un proyecto.' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: 'Enviar respuestas y generar feedback' }),
    )

    expect(
      await screen.findByText('El candidato afirma que ha trabajado con APIs.'),
    ).toBeTruthy()

    expect(generateInterviewFeedback).toHaveBeenCalledWith('test-token', {
      role_id: 'backend',
      answers: { 'backend:0': 'He desarrollado una API REST para un proyecto.' },
    })
  })

  it('records human approval of the feedback', async () => {
    const prepared: InterviewPrepared = {
      role_id: 'backend',
      profile_version: 1,
      taxonomy_version: 1,
      questions: [
        {
          question_id: 'backend:0',
          text: '¿Cómo diseñarías una API REST?',
          skill: 'api_design',
          source: 'role_profile',
        },
      ],
    }

    const result: InterviewResult = {
      ...prepared,
      feedback: {
        claims: [],
        suggestions: [],
        covered_skills: [],
        uncovered_skills: ['api_design'],
        sources: ['role_profile'],
      },
      reviewed: false,
      result_accepted: false,
      incidents: [],
    }

    const approvedResult: InterviewResult = {
      ...result,
      reviewed: true,
      result_accepted: true,
    }

    vi.mocked(prepareInterview).mockResolvedValue(prepared)
    vi.mocked(generateInterviewFeedback).mockResolvedValue(result)
    vi.mocked(reviewInterviewFeedback).mockResolvedValue(approvedResult)

    renderInterviewPage()

    fireEvent.click(screen.getByRole('button', { name: 'Preparar preguntas' }))

    const answer = await screen.findByRole('textbox')
    fireEvent.change(answer, {
      target: { value: 'He trabajado con APIs REST en un proyecto.' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: 'Enviar respuestas y generar feedback' }),
    )

    fireEvent.click(await screen.findByRole('button', { name: 'Aprobar feedback' }))

    expect(
      await screen.findByText(/Has aprobado el feedback durante esta demostración/),
    ).toBeTruthy()

    expect(reviewInterviewFeedback).toHaveBeenCalledWith('test-token', {
      role_id: 'backend',
      answers: { 'backend:0': 'He trabajado con APIs REST en un proyecto.' },
      approved: true,
    })
  })

  it('records rejection of the feedback', async () => {
    const prepared: InterviewPrepared = {
      role_id: 'backend',
      profile_version: 1,
      taxonomy_version: 1,
      questions: [
        {
          question_id: 'backend:0',
          text: '¿Cómo diseñarías una API REST?',
          skill: 'api_design',
          source: 'role_profile',
        },
      ],
    }

    const result: InterviewResult = {
      ...prepared,
      feedback: {
        claims: [],
        suggestions: [],
        covered_skills: [],
        uncovered_skills: ['api_design'],
        sources: ['role_profile'],
      },
      reviewed: false,
      result_accepted: false,
      incidents: [],
    }

    const rejectedResult: InterviewResult = {
      ...result,
      reviewed: false,
      result_accepted: false,
    }

    vi.mocked(prepareInterview).mockResolvedValue(prepared)
    vi.mocked(generateInterviewFeedback).mockResolvedValue(result)
    vi.mocked(reviewInterviewFeedback).mockResolvedValue(rejectedResult)

    renderInterviewPage()

    fireEvent.click(screen.getByRole('button', { name: 'Preparar preguntas' }))

    const answer = await screen.findByRole('textbox')
    fireEvent.change(answer, {
      target: { value: 'He trabajado con APIs REST en un proyecto.' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: 'Enviar respuestas y generar feedback' }),
    )

    fireEvent.click(await screen.findByRole('button', { name: 'No aprobar' }))

    expect(
      await screen.findByText(/Has indicado que no apruebas el feedback/),
    ).toBeTruthy()

    expect(reviewInterviewFeedback).toHaveBeenCalledWith('test-token', {
      role_id: 'backend',
      answers: { 'backend:0': 'He trabajado con APIs REST en un proyecto.' },
      approved: false,
    })
  })
})
