import { requestApiJson } from './api'
import type {
  AnalysisResolutionsPayload,
  ClientClarificationQuestion,
  GeneratedClarificationQuestionsResponse,
  GeneratedDeliverablesResponse,
  ProjectAnalysis,
} from '../types'
import { hasActiveResolutions } from '../utils/sessionSync'

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function hasExactKeys(value: Record<string, unknown>, keys: string[]): boolean {
  return (
    Object.keys(value).length === keys.length &&
    keys.every((key) => Object.prototype.hasOwnProperty.call(value, key))
  )
}

function isText(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0
}

function isGeneratedDeliverable(value: unknown): boolean {
  return (
    isRecord(value) &&
    hasExactKeys(value, [
      'id',
      'title',
      'description',
      'sourceRequirementId',
      'evidence',
      'status',
      'source',
    ]) &&
    typeof value.id === 'string' &&
    /^DEL-(?:UNC-)?\d{3,}$/.test(value.id) &&
    isText(value.title) &&
    typeof value.description === 'string' &&
    typeof value.sourceRequirementId === 'string' &&
    /^(?:REQ|UNC)-\d{3,}$/.test(value.sourceRequirementId) &&
    isText(value.evidence) &&
    value.status === 'pending' &&
    value.source === 'generated'
  )
}

function isClientClarificationQuestion(
  value: unknown,
): value is ClientClarificationQuestion {
  const priorities = ['high', 'medium', 'low']
  const sourceTypes = [
    'missing_information',
    'unclear_requirement',
    'contradiction',
    'unsupported_specification',
  ]
  return (
    isRecord(value) &&
    hasExactKeys(value, [
      'id',
      'question',
      'priority',
      'reason',
      'relatedRequirementId',
      'relatedField',
      'sourceType',
      'evidence',
    ]) &&
    typeof value.id === 'string' &&
    /^Q-\d{3,}$/.test(value.id) &&
    isText(value.question) &&
    typeof value.priority === 'string' &&
    priorities.includes(value.priority) &&
    isText(value.reason) &&
    (value.relatedRequirementId === null ||
      (typeof value.relatedRequirementId === 'string' &&
        /^(?:REQ|UNC)-\d{3,}$/.test(value.relatedRequirementId))) &&
    (value.relatedField === null || isText(value.relatedField)) &&
    typeof value.sourceType === 'string' &&
    sourceTypes.includes(value.sourceType) &&
    (value.evidence === null ||
      (Array.isArray(value.evidence) &&
        value.evidence.length > 0 &&
        value.evidence.every(isText)))
  )
}

function isDeliverablesResponse(
  value: unknown,
): value is GeneratedDeliverablesResponse {
  return (
    isRecord(value) &&
    value.success === true &&
    typeof value.message === 'string' &&
    isRecord(value.data) &&
    hasExactKeys(value.data, ['deliverables']) &&
    Array.isArray(value.data.deliverables) &&
    value.data.deliverables.every(isGeneratedDeliverable)
  )
}

function isQuestionsResponse(
  value: unknown,
): value is GeneratedClarificationQuestionsResponse {
  return (
    isRecord(value) &&
    value.success === true &&
    typeof value.message === 'string' &&
    isRecord(value.data) &&
    hasExactKeys(value.data, ['questions']) &&
    Array.isArray(value.data.questions) &&
    value.data.questions.every(isClientClarificationQuestion)
  )
}

export async function requestDeliverables(
  projectDescription: string,
  analysis: ProjectAnalysis,
  resolutions?: AnalysisResolutionsPayload,
): Promise<GeneratedDeliverablesResponse> {
  const body = hasActiveResolutions(resolutions)
    ? { projectDescription, analysis, resolutions }
    : { projectDescription, analysis }
  return requestApiJson(
    '/deliverables',
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    },
    isDeliverablesResponse,
    'The server returned an unexpected deliverables response.',
  )
}

export async function requestClarificationQuestions(
  projectDescription: string,
  analysis: ProjectAnalysis,
  resolutions?: AnalysisResolutionsPayload,
): Promise<GeneratedClarificationQuestionsResponse> {
  const body = hasActiveResolutions(resolutions)
    ? { projectDescription, analysis, resolutions }
    : { projectDescription, analysis }
  return requestApiJson(
    '/questions',
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    },
    isQuestionsResponse,
    'The server returned an unexpected clarification questions response.',
  )
}
