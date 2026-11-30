export type SeniorityLevel = 'junior' | 'mid' | 'senior'
export type WorkMode = 'remote' | 'hybrid' | 'onsite'
export type ContractType = 'full_time' | 'part_time' | 'internship' | 'freelance'
export type VacancyStatus = 'draft' | 'open' | 'closed'

export interface VacancyCreatePayload {
  title: string
  description: string
  seniority: SeniorityLevel
  location: string | null
  work_mode: WorkMode
  contract_type: ContractType
  salary_min: number | null
  salary_max: number | null
  salary_currency: string | null
  essential_skills: string[]
  desirable_skills: string[]
  status: VacancyStatus
}

export interface VacancyRecord extends VacancyCreatePayload {
  id: number
  company_id: number
  created_at: string
  updated_at: string
}
