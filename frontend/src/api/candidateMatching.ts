import type {
  CandidateEvidenceSnapshot,
  EvaluatedRoleCard,
  EvaluatedSkillRequirement,
  RoleProfileDefinition,
  RoleProfileId,
} from '../types/matching'
import { listEvidences, listProjects } from './projects'

export const MAX_COMPARED_ROLE_CARDS = 3

export const ROLE_PROFILES_V1: RoleProfileDefinition[] = [
  {
    role_id: 'backend',
    name: 'Backend Developer Junior',
    description: 'Perfil orientado al desarrollo de lógica, servicios, APIs y acceso a datos.',
    demo_purpose: 'Comparar proyectos relacionados con lógica de negocio, servicios y gestión de datos.',
    essential_skills: ['sql', 'git'],
    typical_skill_groups: [
      {
        group_id: 'backend_languages',
        description: 'Lenguajes y entornos habituales de desarrollo backend.',
        skills: ['python', 'javascript', 'nodejs'],
      },
      {
        group_id: 'backend_frameworks',
        description: 'Frameworks y herramientas habituales para desarrollar servicios backend.',
        skills: ['fastapi', 'django', 'flask', 'expressjs', 'nestjs'],
      },
    ],
    desirable_skills: ['openapi', 'sqlalchemy', 'pydantic', 'docker', 'pytest'],
    reference_competencies: [
      {
        competency_id: 'security_fundamentals',
        name: 'Fundamentos de seguridad',
        description: 'Conocimiento de principios básicos de seguridad en aplicaciones y APIs.',
        status: 'not_in_taxonomy',
      },
    ],
  },
  {
    role_id: 'frontend',
    name: 'Frontend Developer Junior',
    description: 'Perfil orientado a la construcción de interfaces web y experiencias de usuario.',
    demo_purpose: 'Comparar proyectos relacionados con interfaces, interacción y experiencia de usuario.',
    essential_skills: ['html', 'css', 'git'],
    typical_skill_groups: [
      {
        group_id: 'frontend_languages',
        description: 'Lenguajes habituales para desarrollar interfaces web.',
        skills: ['javascript', 'typescript'],
      },
      {
        group_id: 'frontend_frameworks',
        description: 'Frameworks habituales para construir interfaces web.',
        skills: ['react', 'angular', 'vuejs'],
      },
    ],
    desirable_skills: ['nextjs', 'tailwind_css', 'bootstrap', 'jest', 'vitest', 'playwright'],
    reference_competencies: [
      {
        competency_id: 'api_consumption',
        name: 'Consumo de APIs',
        description: 'Integración de interfaces con servicios y APIs externas.',
        status: 'not_in_taxonomy',
      },
      {
        competency_id: 'basic_accessibility',
        name: 'Accesibilidad web básica',
        description: 'Aplicación de principios básicos de accesibilidad en interfaces web.',
        status: 'not_in_taxonomy',
      },
    ],
  },
  {
    role_id: 'qa_automation',
    name: 'QA Automation Junior',
    description: 'Perfil orientado al diseño, ejecución y automatización de pruebas de software.',
    demo_purpose: 'Mostrar que los perfiles técnicos también abarcan calidad, validación y automatización.',
    essential_skills: ['test_design', 'api_testing', 'git'],
    typical_skill_groups: [
      {
        group_id: 'qa_automation_languages',
        description: 'Lenguajes habituales para desarrollar pruebas automatizadas.',
        skills: ['python'],
      },
      {
        group_id: 'qa_automation_tools',
        description: 'Herramientas habituales para automatizar pruebas de software.',
        skills: ['playwright', 'cypress', 'selenium'],
      },
    ],
    desirable_skills: ['pytest', 'postman', 'github_actions', 'cicd'],
    reference_competencies: [
      {
        competency_id: 'log_analysis',
        name: 'Lectura e interpretación de logs',
        description: 'Capacidad para consultar e interpretar registros durante el análisis de incidencias y pruebas.',
        status: 'not_in_taxonomy',
      },
    ],
  },
]

function normalizeToken(value: string): string {
  return value.trim().toLowerCase().replace(/[\s-]+/g, '_')
}

export async function listReferenceRoleProfiles(): Promise<RoleProfileDefinition[]> {
  return ROLE_PROFILES_V1.map((profile) => ({
    ...profile,
    essential_skills: [...profile.essential_skills],
    desirable_skills: [...profile.desirable_skills],
    typical_skill_groups: profile.typical_skill_groups.map((group) => ({
      ...group,
      skills: [...group.skills],
    })),
    reference_competencies: profile.reference_competencies.map((comp) => ({ ...comp })),
  }))
}

export async function fetchCandidateEvidenceSnapshot(
  accessToken?: string | null,
): Promise<CandidateEvidenceSnapshot> {
  if (!accessToken) {
    return {
      confirmedEvidenceSkills: [],
      evidenceLabelsBySkill: {},
      declaredSkills: [],
    }
  }

  const projects = await listProjects(accessToken)
  const declaredSet = new Set<string>()
  const confirmedSet = new Set<string>()
  const labelsMap: Record<string, Set<string>> = {}

  const evidenceLists = await Promise.all(
    projects.map(async (project) => {
      for (const item of project.stack) {
        const normalized = normalizeToken(item)
        if (normalized) declaredSet.add(normalized)
      }
      const evidences = await listEvidences(accessToken, project.id)
      return { project, evidences }
    }),
  )

  for (const { project, evidences } of evidenceLists) {
    for (const ev of evidences) {
      if (ev.status !== 'confirmed') continue
      const tokens = [normalizeToken(ev.canonical_id), normalizeToken(ev.matched_term)].filter(Boolean)
      const label = `${project.name}: ${ev.skill_label} (${ev.matched_term})`
      for (const token of tokens) {
        confirmedSet.add(token)
        if (!labelsMap[token]) labelsMap[token] = new Set<string>()
        labelsMap[token].add(label)
      }
    }
  }

  const evidenceLabelsBySkill: Record<string, string[]> = {}
  for (const [key, setVal] of Object.entries(labelsMap)) {
    evidenceLabelsBySkill[key] = Array.from(setVal)
  }

  return {
    confirmedEvidenceSkills: Array.from(confirmedSet),
    evidenceLabelsBySkill,
    declaredSkills: Array.from(declaredSet),
  }
}

export function evaluateRoleProfileCard(
  profile: RoleProfileDefinition,
  snapshot: CandidateEvidenceSnapshot,
): EvaluatedRoleCard {
  const confirmedSet = new Set(snapshot.confirmedEvidenceSkills.map(normalizeToken))
  const declaredSet = new Set(snapshot.declaredSkills.map(normalizeToken))

  const requirements: EvaluatedSkillRequirement[] = []

  for (const rawSkill of profile.essential_skills) {
    const token = normalizeToken(rawSkill)
    const isConfirmed = confirmedSet.has(token)
    const isDeclared = declaredSet.has(token)
    const coverageStatus = isConfirmed
      ? 'confirmed_evidence'
      : isDeclared
        ? 'declared_only'
        : 'missing_gap'

    requirements.push({
      skill: rawSkill,
      category: 'essential',
      coverageStatus,
      evidenceLabels: isConfirmed ? snapshot.evidenceLabelsBySkill[token] ?? [] : [],
    })
  }

  for (const rawSkill of profile.desirable_skills) {
    const token = normalizeToken(rawSkill)
    const isConfirmed = confirmedSet.has(token)
    const isDeclared = declaredSet.has(token)
    const coverageStatus = isConfirmed
      ? 'confirmed_evidence'
      : isDeclared
        ? 'declared_only'
        : 'missing_gap'

    requirements.push({
      skill: rawSkill,
      category: 'desirable',
      coverageStatus,
      evidenceLabels: isConfirmed ? snapshot.evidenceLabelsBySkill[token] ?? [] : [],
    })
  }

  const essentialReqs = requirements.filter((item) => item.category === 'essential')
  const desirableReqs = requirements.filter((item) => item.category === 'desirable')

  const essentialConfirmedCount = essentialReqs.filter(
    (item) => item.coverageStatus === 'confirmed_evidence',
  ).length
  const essentialDeclaredOnlyCount = essentialReqs.filter(
    (item) => item.coverageStatus === 'declared_only',
  ).length
  const essentialGapCount = essentialReqs.filter(
    (item) => item.coverageStatus === 'missing_gap',
  ).length

  const desirableConfirmedCount = desirableReqs.filter(
    (item) => item.coverageStatus === 'confirmed_evidence',
  ).length
  const desirableDeclaredOnlyCount = desirableReqs.filter(
    (item) => item.coverageStatus === 'declared_only',
  ).length

  const confirmedSkills = requirements
    .filter((item) => item.coverageStatus === 'confirmed_evidence')
    .map((item) => item.skill)
  const declaredOnlySkills = requirements
    .filter((item) => item.coverageStatus === 'declared_only')
    .map((item) => item.skill)
  const gapSkills = essentialReqs
    .filter((item) => item.coverageStatus === 'missing_gap')
    .map((item) => item.skill)

  const actionableSteps: string[] = []
  if (declaredOnlySkills.length > 0) {
    actionableSteps.push(
      `Registra y confirma evidencia de proyecto para tus competencias declaradas: ${declaredOnlySkills.join(', ')}.`,
    )
  }
  if (gapSkills.length > 0) {
    actionableSteps.push(
      `Incorpora y valida en un proyecto las competencias esenciales pendientes: ${gapSkills.join(', ')}.`,
    )
  }
  const missingDesirable = desirableReqs
    .filter((item) => item.coverageStatus === 'missing_gap')
    .map((item) => item.skill)
  if (missingDesirable.length > 0 && actionableSteps.length < 3) {
    actionableSteps.push(
      `Explora prácticas o evidencias en competencias deseables del perfil: ${missingDesirable.slice(0, 3).join(', ')}.`,
    )
  }
  if (actionableSteps.length === 0) {
    actionableSteps.push(
      `Mantén actualizadas tus evidencias confirmadas para el perfil ${profile.name}.`,
    )
  }

  return {
    roleId: profile.role_id as RoleProfileId,
    name: profile.name,
    description: profile.description,
    essentialTotal: essentialReqs.length,
    essentialConfirmedCount,
    essentialDeclaredOnlyCount,
    essentialGapCount,
    desirableTotal: desirableReqs.length,
    desirableConfirmedCount,
    desirableDeclaredOnlyCount,
    requirements,
    confirmedSkills,
    declaredOnlySkills,
    gapSkills,
    actionableSteps: actionableSteps.slice(0, 3),
  }
}
