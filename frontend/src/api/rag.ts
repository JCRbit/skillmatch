import { apiRequest } from './http'
import type { components } from './schema'

export type RagAnswer = components['schemas']['RagAnswerRead']

export function askAboutVacancy(
  vacancyId: number,
  question: string,
  accessToken: string,
): Promise<RagAnswer> {
  return apiRequest<RagAnswer>(`/jobs/${vacancyId}/chat`, {
    method: 'POST',
    accessToken,
    body: { question },
  })
}
