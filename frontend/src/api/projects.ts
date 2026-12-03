import type {
  Evidence,
  EvidenceAuditEntry,
  EvidenceReviewPayload,
  GitHubRepositoryPreview,
  Project,
  ProjectCreatePayload,
  ProjectWithEvidences,
} from '../types/projects'
import { apiRequest } from './http'

const PROJECTS_PATH = '/candidates/me/projects'

/** Pide una vista previa opcional de un único repositorio público, sin crear el proyecto. */
export function previewGitHubRepository(
  accessToken: string,
  repositoryUrl: string,
): Promise<GitHubRepositoryPreview> {
  return apiRequest<GitHubRepositoryPreview>(`${PROJECTS_PATH}/github/preview`, {
    method: 'POST', accessToken, body: { repository_url: repositoryUrl },
  })
}

/** `GET /candidates/me/projects` — proyectos del candidato autenticado. */
export function listProjects(accessToken: string): Promise<Project[]> {
  return apiRequest<Project[]>(PROJECTS_PATH, { method: 'GET', accessToken })
}

/** `POST /candidates/me/projects` — crea el proyecto y devuelve las evidencias propuestas. */
export function createProject(
  accessToken: string,
  payload: ProjectCreatePayload,
): Promise<ProjectWithEvidences> {
  return apiRequest<ProjectWithEvidences>(PROJECTS_PATH, {
    method: 'POST',
    accessToken,
    body: payload,
  })
}

/** `GET /candidates/me/projects/{id}/evidences` — señales detectadas, incluidas las retiradas. */
export function listEvidences(accessToken: string, projectId: number): Promise<Evidence[]> {
  return apiRequest<Evidence[]>(`${PROJECTS_PATH}/${projectId}/evidences`, {
    method: 'GET',
    accessToken,
  })
}

/** `PATCH …/evidences/{id}` — confirma, corrige o retira una señal (queda auditado en servidor). */
export function reviewEvidence(
  accessToken: string,
  projectId: number,
  evidenceId: number,
  payload: EvidenceReviewPayload,
): Promise<Evidence> {
  return apiRequest<Evidence>(`${PROJECTS_PATH}/${projectId}/evidences/${evidenceId}`, {
    method: 'PATCH',
    accessToken,
    body: payload,
  })
}


/** `GET .../evidences/{id}/audit` — historial de revisiones de una evidencia. */
export function listEvidenceAudit(
  accessToken: string,
  projectId: number,
  evidenceId: number,
): Promise<EvidenceAuditEntry[]> {
  return apiRequest<EvidenceAuditEntry[]>(
    `${PROJECTS_PATH}/${projectId}/evidences/${evidenceId}/audit`,
    { method: 'GET', accessToken },
  )
}
