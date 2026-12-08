// @vitest-environment jsdom
import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { STATUS_LABEL, buildMergedStatusItems, filterStatusItems } from '../api/companyMatchStatus'
import i18n from '../i18n'
import { CompanyMatchStatusPanel } from './CompanyMatchStatusPanel'

describe('CompanyMatchStatusPanel helpers', () => {
  it('merges items and interestedCandidateIds, filters by status and maps labels', () => {
    const merged = buildMergedStatusItems(
      [{ id: 'req-1', candidateId: 4, roleTrack: 'Data Analyst', vacancyTitle: 'Analista Junior', status: 'pending_review', updatedAt: 'Hoy' }],
      [7],
    )
    expect(merged).toHaveLength(2)
    expect(STATUS_LABEL.expressed).toBe('Interés expresado (pendiente de respuesta)')
    const reviewOnly = filterStatusItems(merged, 'pending_review')
    expect(reviewOnly).toHaveLength(1)
    expect(reviewOnly[0].candidateId).toBe(4)
    const allItems = filterStatusItems(merged, 'all')
    expect(allItems).toHaveLength(2)
  })

  it('renders panel labels in English', async () => {
    await i18n.changeLanguage('en')
    render(<CompanyMatchStatusPanel items={[]} interestedCandidateIds={[7]} onWithdraw={() => {}} />)
    expect(screen.getByText('Request and follow-up status')).toBeDefined()
    expect(screen.getByText('Withdraw interest')).toBeDefined()
    expect(screen.getByText('Interest expressed')).toBeDefined()
    await i18n.changeLanguage('es')
  })
})
