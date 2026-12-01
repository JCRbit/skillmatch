import type {
  CandidateEvidenceItem,
  CandidateEvidenceSnapshot,
  CandidateSkillItem,
  RoleCardEvaluation,
} from '../types/matching'
import type { VacancyRecord } from '../types/vacancy'

const API_BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000'
const API_V1_URL = `${API_BASE_URL}/api/v1`

export async function fetchCandidateEvidenceSnapshot(
  accessToken?: string | null,
): Promise<CandidateEvidenceSnapshot> {
  const headers: Record<string, string> = {}
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`

  const [skillsRes, projectsRes] = await Promise.all([
    fetch(`${API_V1_URL}/candidates/me/skills`, { method: 'GET', headers }),
    fetch(`${API_V1_URL}/candidates/me/projects`, { method: 'GET', headers }),
  ])

  const declaredSkills: string[] = []
  if (skillsRes.ok) {
    const skillsData = (await skillsRes.json()) as Array<CandidateSkillItem | { name?: string }>
    for (const item of skillsData) {
      const label =
        'skill_name' in item && item.skill_name
          ? item.skill_name
          : 'name' in item
            ? item.name
            : undefined
      if (label) declaredSkills.push(label)
    }
  }

  const confirmedEvidences: string[] = []
  if (projectsRes.ok) {
    const projectsData = (await projectsRes.json()) as Array<{
      evidences?: CandidateEvidenceItem[]
    }>
    for (const project of projectsData) {
      for (const ev of project.evidences ?? []) {
        if (ev.status === 'confirmed') {
          confirmedEvidences.push(ev.skill_name ?? ev.title)
        }
      }
    }
  }

  return { declaredSkills, confirmedEvidences }
}

function norm(value: string): string {
  return value.trim().toLowerCase()
}

export function evaluateVacancyRoleCard(
  vacancy: VacancyRecord,
  snapshot: CandidateEvidenceSnapshot,
): RoleCardEvaluation {
  const pool = new Set(
    [...snapshot.declaredSkills, ...snapshot.confirmedEvidences].map(norm),
  )

  const coveredEssential = vacancy.essential_skills.filter((s) => pool.has(norm(s)))
  const missingEssential = vacancy.essential_skills.filter((s) => !pool.has(norm(s)))
  const coveredDesirable = vacancy.desirable_skills.filter((s) => pool.has(norm(s)))
  const missingDesirable = vacancy.desirable_skills.filter((s) => !pool.has(norm(s)))

  const coveredCount = coveredEssential.length + coveredDesirable.length
  const totalCount = vacancy.essential_skills.length + vacancy.desirable_skills.length

  const steps: string[] = []
  if (missingEssential.length > 0) {
    steps.push(`Aporta evidencia práctica para: ${missingEssential.slice(0, 2).join(', ')}.`)
  }
  if (missingDesirable.length > 0) {
    steps.push(`Vincula un proyecto con evidencia deseable en ${missingDesirable[0]}.`)
  }
  if (coveredEssential.length > 0) {
    steps.push(`Confirma tus evidencias de ${coveredEssential.slice(0, 2).join(', ')}.`)
  }
  while (steps.length < 3) {
    steps.push('Revisa requisitos objetivos de la vacante y confirma tus evidencias.')
  }

  return {
    vacancy,
    coveredEssential,
    missingEssential,
    coveredDesirable,
    missingDesirable,
    coveredCount,
    totalCount,
    actionableSteps: steps.slice(0, 3),
  }
}