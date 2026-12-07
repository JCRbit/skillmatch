import type { components } from './schema'
import { apiRequest } from './http'

export type InterviewRequest = components['schemas']['InterviewRequest']
export type InterviewAnswersRequest = components['schemas']['InterviewAnswersRequest']
export type InterviewReviewRequest = components['schemas']['InterviewReviewRequest']
export type InterviewPrepared = components['schemas']['InterviewPreparedRead']
export type InterviewResult = components['schemas']['InterviewResultRead']

export function prepareInterview(
  accessToken: string,
  request: InterviewRequest,
): Promise<InterviewPrepared> {
  return apiRequest<InterviewPrepared>('/interviews/prepare', {
    method: 'POST',
    accessToken,
    body: request,
  })
}

export function generateInterviewFeedback(
  accessToken: string,
  request: InterviewAnswersRequest,
): Promise<InterviewResult> {
  return apiRequest<InterviewResult>('/interviews/feedback', {
    method: 'POST',
    accessToken,
    body: request,
  })
}

export function reviewInterviewFeedback(
  accessToken: string,
  request: InterviewReviewRequest,
): Promise<InterviewResult> {
  return apiRequest<InterviewResult>('/interviews/review', {
    method: 'POST',
    accessToken,
    body: request,
  })
}
