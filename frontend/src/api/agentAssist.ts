import type { components } from './schema'
import { apiRequest } from './http'

export type ProfileImprovement = components['schemas']['ProfileImprovementRead']
export type ProfileAssistance = components['schemas']['ProfileAssistanceRead']

export function generateProfileAssistance(
  accessToken: string,
): Promise<ProfileAssistance> {
  return apiRequest<ProfileAssistance>('/agent-assist/profile-assistance', {
    method: 'POST',
    accessToken,
  })
}
