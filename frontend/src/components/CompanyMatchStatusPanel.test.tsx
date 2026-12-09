import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { CompanyCandidateInterestRecord, MatchRecord } from '../api/interactions'
import { CompanyMatchStatusPanel } from './CompanyMatchStatusPanel'

const interest: CompanyCandidateInterestRecord = {
  candidate_id: 42,
  vacancy_id: 7,
  state: 'active',
  created_at: '2026-12-08T10:00:00Z',
  updated_at: '2026-12-08T10:00:00Z',
  profile: {
    display_name: 'Ana P.',
    summary: 'Desarrolladora backend junior',
    city: 'Madrid',
    skills: [{ name: 'Python', level: 'intermediate' }],
  },
}

const match: MatchRecord = {
  id: 11,
  vacancy_id: 7,
  candidate_id: 42,
  company_id: 3,
  state: 'active',
  contact_released: false,
  created_at: '2026-12-08T10:01:00Z',
  closed_at: null,
  contact: null,
}

describe('CompanyMatchStatusPanel', () => {
  afterEach(cleanup)

  it('shows the shared profile and lets the company express interest', () => {
    const onExpressInterest = vi.fn()

    render(
      <CompanyMatchStatusPanel
        items={[interest]}
        matches={[]}
        vacancyTitles={new Map([[7, 'Backend junior']])}
        pendingInterestKey={null}
        onExpressInterest={onExpressInterest}
      />,
    )

    expect(screen.getByText('Ana P.')).toBeInTheDocument()
    expect(screen.getByText('Vacante:')).toBeInTheDocument()
    expect(screen.getByText('Backend junior')).toBeInTheDocument()
    expect(screen.getByText('Python')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Mostrar interés' }))
    expect(onExpressInterest).toHaveBeenCalledWith(interest)
  })

  it('shows mutual interest without exposing contact before candidate consent', () => {
    render(
      <CompanyMatchStatusPanel
        items={[interest]}
        matches={[match]}
        vacancyTitles={new Map([[7, 'Backend junior']])}
        pendingInterestKey={null}
        onExpressInterest={vi.fn()}
      />,
    )

    expect(screen.getByText('Interés mutuo')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Mostrar interés' })).not.toBeInTheDocument()
    expect(screen.getByText(/cuando el candidato lo autorice/)).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /@/ })).not.toBeInTheDocument()
  })
})
