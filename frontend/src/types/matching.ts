import type { VacancyRecord } from './vacancy'

export interface CandidateSkillItem {
  id: number
  skill_name: string
  level?: string | null
}

export interface CandidateEvidenceItem {
  id: number
  title: string
  skill_name?: string | null
  status: 'proposed' | 'confirmed' | 'rejected' | 'withdrawn'
}

export interface CandidateEvidenceSnapshot {
  declaredSkills: string[]
  confirmedEvidences: string[]
}

export interface RoleCardEvaluation {
  vacancy: VacancyRecord
  coveredEssential: string[]
  missingEssential: string[]
  coveredDesirable: string[]
  missingDesirable: string[]
  coveredCount: number
  totalCount: number
  actionableSteps: string[]
}