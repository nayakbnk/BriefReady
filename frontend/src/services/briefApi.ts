import { requestApiJson } from './api'
import type {
  AnalysisResolutionsPayload,
  BriefItem,
  ProjectAnalysis,
  ProjectBrief,
  ProjectBriefResponse,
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

function isBriefItem(value: unknown): value is BriefItem {
  if (
    !isRecord(value) ||
    !hasExactKeys(value, ['id', 'sourceId', 'text', 'status', 'evidence', 'note']) ||
    !isText(value.id) ||
    !isText(value.text) ||
    !['confirmed', 'unclear', 'potential', 'missing'].includes(String(value.status)) ||
    !(value.sourceId === null || isText(value.sourceId)) ||
    !(value.evidence === null || isText(value.evidence)) ||
    !(value.note === null || isText(value.note))
  ) {
    return false
  }
  return true
}

const briefListFields = [
  'objectives',
  'confirmedRequirements',
  'functionalRequirements',
  'potentialDeliverables',
  'constraints',
  'deadlines',
  'milestones',
  'responsibilities',
  'acceptanceCriteria',
  'unclearRequirements',
  'missingInformation',
]

export function isProjectBrief(value: unknown): value is ProjectBrief {
  if (
    !isRecord(value) ||
    !hasExactKeys(value, ['title', 'overview', ...briefListFields]) ||
    !isText(value.title) ||
    !isText(value.overview)
  ) {
    return false
  }

  return briefListFields.every((field) => {
    const items = value[field]
    return Array.isArray(items) && items.every(isBriefItem)
  })
}

function isProjectBriefResponse(value: unknown): value is ProjectBriefResponse {
  return (
    isRecord(value) &&
    value.success === true &&
    typeof value.message === 'string' &&
    isRecord(value.data) &&
    hasExactKeys(value.data, ['projectBrief']) &&
    isProjectBrief(value.data.projectBrief)
  )
}

export async function requestProjectBrief(
  projectDescription: string,
  analysis: ProjectAnalysis,
  resolutions?: AnalysisResolutionsPayload,
): Promise<ProjectBriefResponse> {
  const body = hasActiveResolutions(resolutions)
    ? { projectDescription, analysis, resolutions }
    : { projectDescription, analysis }
  return requestApiJson(
    '/brief',
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    },
    isProjectBriefResponse,
    'The server returned an unexpected project brief response.',
  )
}
