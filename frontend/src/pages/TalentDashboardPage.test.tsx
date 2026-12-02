// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { listCandidateMatches, releaseMatchContact } from '../api/interactions'
import { TalentDashboardPage } from './TalentDashboardPage'

vi.mock('../api/interactions', () => ({
  listCandidateMatches: vi.fn(),
  releaseMatchContact: vi.fn(),
}))

vi.mock('../context/useAuth', () => ({
  useAuth: () => ({
    session: { accessToken: 'candidate-token', email: 'candidate@example.test', role: 'talento' },
  }),
}))

const pendingMatch = {
  id: 8,
  candidate_id: 3,
  company_id: 4,
  vacancy_id: 12,
  state: 'active' as const,
  contact_released: false,
  created_at: '2026-12-01T10:00:00Z',
  closed_at: null,
  contact: null,
}

describe('TalentDashboardPage', () => {
  afterEach(cleanup)

  beforeEach(() => {
    vi.mocked(listCandidateMatches).mockReset()
    vi.mocked(releaseMatchContact).mockReset()
  })

  it('lets the candidate explicitly release contact for one mutual match', async () => {
    vi.mocked(listCandidateMatches).mockResolvedValue([pendingMatch])
    vi.mocked(releaseMatchContact).mockResolvedValue({
      ...pendingMatch,
      contact_released: true,
      contact: { name: 'SkillMatch Labs', email: 'team@example.test' },
    })

    render(
      <MemoryRouter>
        <TalentDashboardPage />
      </MemoryRouter>,
    )
    const authorize = await screen.findByRole('button', { name: 'Autorizar compartir mi contacto' })
    fireEvent.click(authorize)

    await screen.findByRole('link', { name: 'team@example.test' })
    expect(releaseMatchContact).toHaveBeenCalledWith('candidate-token', pendingMatch.id)
  })

  it('does not show contact before the candidate gives permission', async () => {
    vi.mocked(listCandidateMatches).mockResolvedValue([pendingMatch])
    render(
      <MemoryRouter>
        <TalentDashboardPage />
      </MemoryRouter>,
    )

    await waitFor(() => expect(screen.getByText(/Hay interés mutuo/)).toBeTruthy())
    expect(screen.queryByText('team@example.test')).toBeNull()
  })
})
