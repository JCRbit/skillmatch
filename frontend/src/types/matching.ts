export type RoleProfileId = 'backend' | 'frontend' | 'qa_automation'

export type SkillCoverageStatus = 'confirmed_evidence' | 'declared_only' | 'missing_gap'

export interface RoleSkillGroup {
  group_id: string
  description: string
  skills: string[]
}

export interface RoleReferenceCompetency {
  competency_id: string
  name: string
  description: string
  status: string
}

export interface RoleProfileDefinition {
  role_id: RoleProfileId
  name: string
  description: string
  demo_purpose: string
  essential_skills: string[]
  typical_skill_groups: RoleSkillGroup[]
  desirable_skills: string[]
  reference_competencies: RoleReferenceCompetency[]
}

export interface EvaluatedSkillRequirement {
  skill: string
  category: 'essential' | 'desirable'
  coverageStatus: SkillCoverageStatus
  evidenceLabels: string[]
}

export interface CandidateEvidenceSnapshot {
  confirmedEvidenceSkills: string[]
  evidenceLabelsBySkill: Record<string, string[]>
  declaredSkills: string[]
}

export interface EvaluatedRoleCard {
  roleId: RoleProfileId
  name: string
  description: string
  essentialTotal: number
  essentialConfirmedCount: number
  essentialDeclaredOnlyCount: number
  essentialGapCount: number
  desirableTotal: number
  desirableConfirmedCount: number
  desirableDeclaredOnlyCount: number
  requirements: EvaluatedSkillRequirement[]
  confirmedSkills: string[]
  declaredOnlySkills: string[]
  gapSkills: string[]
  actionableSteps: string[]
}
