import type {
  AnalyzeRequestResponse,
  ApiErrorResponse,
  BackendHealthResponse,
  EvaluatedResolution,
  RequirementResolutionResponse,
} from '../types'
import type {
  AnalysisConstraint,
  AnalysisDeadline,
  AnalysisResponsibility,
  ClarificationQuestion,
  ConfirmedRequirement,
  Contradiction,
  ContradictionVerification,
  EvidenceMatchVerification,
  EvidenceVerification,
  MissingInformation,
  PotentialDeliverable,
  ProjectAnalysis,
  RequirementRelationship,
  UnclearRequirement,
  UnverifiedRequirement,
} from '../types'

const configuredApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim()

if (!configuredApiBaseUrl) {
  throw new Error('VITE_API_BASE_URL must be configured.')
}

const normalizedApiBaseUrl = configuredApiBaseUrl.replace(/\/+$/, '')

export const API_BASE_URL = normalizedApiBaseUrl.endsWith('/api')
  ? normalizedApiBaseUrl
  : `${normalizedApiBaseUrl}/api`
const DEFAULT_API_TIMEOUT_MS = 45_000
const ANALYSIS_API_TIMEOUT_MS = 305_000
const HEALTH_CHECK_TIMEOUT_MS = 45_000
const DOCUMENT_EXPORT_TIMEOUT_MS = 60_000

export type ApiFileResponse = {
  blob: Blob
  contentDisposition: string | null
}

export class ApiRequestError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message)
    this.name = 'ApiRequestError'
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function hasExactKeys(value: Record<string, unknown>, keys: string[]): boolean {
  return (
    Object.keys(value).length === keys.length &&
    keys.every((key) => Object.prototype.hasOwnProperty.call(value, key))
  )
}

function isNonEmptyString(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0
}

function isNonEmptyStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every(isNonEmptyString)
}

function hasId(
  value: Record<string, unknown>,
  prefix: string,
  allowExtendedNumber = false,
): boolean {
  const numberPattern = allowExtendedNumber ? '\\d{3,}' : '\\d{3}'
  return typeof value.id === 'string' && new RegExp(`^${prefix}-${numberPattern}$`).test(value.id)
}

function isMatchType(value: unknown): value is 'exact' | 'normalized' | 'none' {
  return value === 'exact' || value === 'normalized' || value === 'none'
}

function isVerification(value: unknown): value is EvidenceVerification {
  if (
    !isRecord(value) ||
    !hasExactKeys(value, [
      'quoteFound',
      'matchType',
      'interpretationSupported',
      'matchedEvidence',
      'status',
      'reason',
    ]) ||
    typeof value.quoteFound !== 'boolean' ||
    !isMatchType(value.matchType) ||
    typeof value.interpretationSupported !== 'boolean' ||
    !(value.matchedEvidence === null || isNonEmptyString(value.matchedEvidence)) ||
    !isNonEmptyString(value.reason) ||
    !['confirmed', 'unclear', 'missing', 'unverified'].includes(String(value.status))
  ) {
    return false
  }

  if (value.status === 'confirmed' || value.status === 'unclear') {
    return (
      value.quoteFound &&
      value.matchType !== 'none' &&
      value.interpretationSupported &&
      isNonEmptyString(value.matchedEvidence)
    )
  }
  if (value.status === 'missing') {
    return (
      !value.quoteFound &&
      value.matchType === 'none' &&
      !value.interpretationSupported &&
      value.matchedEvidence === null
    )
  }
  return value.quoteFound
    ? value.matchType !== 'none' && isNonEmptyString(value.matchedEvidence)
    : value.matchType === 'none' &&
        value.matchedEvidence === null &&
        !value.interpretationSupported
}

const ANALYSIS_CATEGORIES: readonly string[] = [
  'functional',
  'non-functional',
  'content',
  'design',
  'integration',
  'security',
  'performance',
  'other',
]

function isConfirmedRequirement(value: unknown): value is ConfirmedRequirement {
  return (
    isRecord(value) &&
    hasExactKeys(value, [
      'id',
      'requirement',
      'evidence',
      'category',
      'status',
      'verification',
    ]) &&
    hasId(value, 'REQ') &&
    isNonEmptyString(value.requirement) &&
    isNonEmptyString(value.evidence) &&
    typeof value.category === 'string' &&
    ANALYSIS_CATEGORIES.includes(value.category) &&
    value.status === 'confirmed' &&
    isVerification(value.verification) &&
    value.verification.status === 'confirmed'
  )
}

function isUnclearRequirement(value: unknown): value is UnclearRequirement {
  return (
    isRecord(value) &&
    hasExactKeys(value, [
      'id',
      'requirement',
      'evidence',
      'reason',
      'status',
      'verification',
    ]) &&
    hasId(value, 'UNC', true) &&
    isNonEmptyString(value.requirement) &&
    isNonEmptyString(value.evidence) &&
    isNonEmptyString(value.reason) &&
    value.status === 'unclear' &&
    isVerification(value.verification) &&
    value.verification.status === 'unclear'
  )
}

function isMissingInformation(value: unknown): value is MissingInformation {
  return (
    isRecord(value) &&
    hasExactKeys(value, ['id', 'field', 'reason', 'status', 'verification']) &&
    hasId(value, 'MIS') &&
    isNonEmptyString(value.field) &&
    isNonEmptyString(value.reason) &&
    value.status === 'missing' &&
    isVerification(value.verification) &&
    value.verification.status === 'missing'
  )
}

function isEvidenceMatchVerification(
  value: unknown,
): value is EvidenceMatchVerification {
  return (
    isRecord(value) &&
    hasExactKeys(value, ['quoteFound', 'matchType', 'matchedEvidence']) &&
    value.quoteFound === true &&
    (value.matchType === 'exact' || value.matchType === 'normalized') &&
    isNonEmptyString(value.matchedEvidence)
  )
}

function isEvidenceMatchVerificationArray(
  value: unknown,
): value is EvidenceMatchVerification[] {
  return Array.isArray(value) && value.every(isEvidenceMatchVerification)
}

function isContradictionVerification(
  value: unknown,
): value is ContradictionVerification {
  if (
    !isRecord(value) ||
    !hasExactKeys(value, [
      'status',
      'interpretationSupported',
      'evidenceMatches',
      'reason',
    ])
  ) {
    return false
  }

  return (
    value.status === 'confirmed' &&
    value.interpretationSupported === true &&
    isNonEmptyString(value.reason) &&
    isEvidenceMatchVerificationArray(value.evidenceMatches)
  )
}

function isContradiction(value: unknown): value is Contradiction {
  if (!isRecord(value) || !hasExactKeys(value, [
    'id',
    'description',
    'evidence',
    'reason',
    'verification',
  ])) {
    return false
  }

  const evidence = value.evidence
  const verification = value.verification
  if (
    !hasId(value, 'CON') ||
    !isNonEmptyString(value.description) ||
    !isNonEmptyStringArray(evidence) ||
    evidence.length < 2 ||
    !isNonEmptyString(value.reason) ||
    !isContradictionVerification(verification) ||
    verification.evidenceMatches.length !== evidence.length
  ) {
    return false
  }

  return evidence.every((quote, index) => {
    const match = verification.evidenceMatches[index]
    return match !== undefined && match.matchedEvidence === quote
  })
}

function isAnalysisConstraint(value: unknown): value is AnalysisConstraint {
  return (
    isRecord(value) &&
    hasExactKeys(value, ['id', 'constraint', 'evidence', 'status', 'verification']) &&
    hasId(value, 'CST') &&
    isNonEmptyString(value.constraint) &&
    isNonEmptyString(value.evidence) &&
    (value.status === 'confirmed' || value.status === 'unclear') &&
    isVerification(value.verification) &&
    value.verification.status === value.status
  )
}

function isAnalysisDeadline(value: unknown): value is AnalysisDeadline {
  return (
    isRecord(value) &&
    hasExactKeys(value, ['id', 'deadline', 'evidence', 'status', 'verification']) &&
    hasId(value, 'DDL') &&
    isNonEmptyString(value.deadline) &&
    isNonEmptyString(value.evidence) &&
    (value.status === 'confirmed' || value.status === 'unclear') &&
    isVerification(value.verification) &&
    value.verification.status === value.status
  )
}

function isAnalysisResponsibility(value: unknown): value is AnalysisResponsibility {
  return (
    isRecord(value) &&
    hasExactKeys(value, ['id', 'responsibility', 'evidence', 'status', 'verification']) &&
    hasId(value, 'RES') &&
    isNonEmptyString(value.responsibility) &&
    isNonEmptyString(value.evidence) &&
    (value.status === 'confirmed' || value.status === 'unclear') &&
    isVerification(value.verification) &&
    value.verification.status === value.status
  )
}

function isPotentialDeliverable(value: unknown): value is PotentialDeliverable {
  return (
    isRecord(value) &&
    hasExactKeys(value, ['id', 'deliverable', 'evidence', 'status', 'verification']) &&
    hasId(value, 'DEL') &&
    isNonEmptyString(value.deliverable) &&
    isNonEmptyString(value.evidence) &&
    (value.status === 'confirmed' || value.status === 'unclear') &&
    isVerification(value.verification) &&
    value.verification.status === value.status
  )
}

function isUnverifiedRequirement(value: unknown): value is UnverifiedRequirement {
  const sourceTypes = [
    'requirement',
    'constraint',
    'deadline',
    'responsibility',
    'deliverable',
    'missingInformation',
    'contradiction',
  ]
  return (
    isRecord(value) &&
    hasExactKeys(value, [
      'id',
      'sourceType',
      'requirement',
      'evidence',
      'evidenceQuotes',
      'category',
      'reason',
      'status',
      'verification',
    ]) &&
    isNonEmptyString(value.id) &&
    typeof value.sourceType === 'string' &&
    sourceTypes.includes(value.sourceType) &&
    isNonEmptyString(value.requirement) &&
    (value.evidence === null || typeof value.evidence === 'string') &&
    (value.evidenceQuotes === null ||
      (Array.isArray(value.evidenceQuotes) && value.evidenceQuotes.every(isNonEmptyString))) &&
    (value.category === null ||
      (typeof value.category === 'string' && ANALYSIS_CATEGORIES.includes(value.category))) &&
    isNonEmptyString(value.reason) &&
    value.status === 'unverified' &&
    isVerification(value.verification) &&
    value.verification.status === 'unverified'
  )
}

function isClarificationQuestion(value: unknown): value is ClarificationQuestion {
  return (
    isRecord(value) &&
    hasExactKeys(value, ['id', 'question', 'relatedField', 'priority', 'reason']) &&
    hasId(value, 'QST') &&
    isNonEmptyString(value.question) &&
    isNonEmptyString(value.relatedField) &&
    (value.priority === 'high' || value.priority === 'medium' || value.priority === 'low') &&
    isNonEmptyString(value.reason)
  )
}

function isRequirementRelationship(value: unknown): value is RequirementRelationship {
  const relationshipTypes = [
    'depends_on',
    'prerequisite_for',
    'related_to',
    'blocked_by_unresolved',
  ]
  return (
    isRecord(value) &&
    hasExactKeys(value, [
      'id',
      'sourceId',
      'targetId',
      'type',
      'description',
      'certainty',
      'evidence',
      'status',
      'verification',
    ]) &&
    hasId(value, 'REL', true) &&
    isNonEmptyString(value.sourceId) &&
    isNonEmptyString(value.targetId) &&
    value.sourceId !== value.targetId &&
    typeof value.type === 'string' &&
    relationshipTypes.includes(value.type) &&
    isNonEmptyString(value.description) &&
    (value.certainty === 'explicit' || value.certainty === 'uncertain') &&
    (value.evidence === null || isNonEmptyString(value.evidence)) &&
    (value.status === 'confirmed' || value.status === 'uncertain') &&
    isVerification(value.verification)
  )
}

export function isProjectAnalysis(value: unknown): value is ProjectAnalysis {
  const baseFields = [
    'projectOverview',
    'confirmedRequirements',
    'unclearRequirements',
    'missingInformation',
    'unverifiedRequirements',
    'contradictions',
    'constraints',
    'deadlines',
    'responsibilities',
    'potentialDeliverables',
    'clarificationQuestions',
  ]
  if (!isRecord(value)) {
    return false
  }
  const hasRelationships = Object.prototype.hasOwnProperty.call(
    value,
    'requirementRelationships',
  )
  const expectedFields = hasRelationships
    ? [...baseFields, 'requirementRelationships']
    : baseFields

  return (
    hasExactKeys(value, expectedFields) &&
    isNonEmptyString(value.projectOverview) &&
    Array.isArray(value.confirmedRequirements) &&
    value.confirmedRequirements.every(isConfirmedRequirement) &&
    Array.isArray(value.unclearRequirements) &&
    value.unclearRequirements.every(isUnclearRequirement) &&
    Array.isArray(value.missingInformation) &&
    value.missingInformation.every(isMissingInformation) &&
    Array.isArray(value.unverifiedRequirements) &&
    value.unverifiedRequirements.every(isUnverifiedRequirement) &&
    Array.isArray(value.contradictions) &&
    value.contradictions.every(isContradiction) &&
    Array.isArray(value.constraints) &&
    value.constraints.every(isAnalysisConstraint) &&
    Array.isArray(value.deadlines) &&
    value.deadlines.every(isAnalysisDeadline) &&
    Array.isArray(value.responsibilities) &&
    value.responsibilities.every(isAnalysisResponsibility) &&
    Array.isArray(value.potentialDeliverables) &&
    value.potentialDeliverables.every(isPotentialDeliverable) &&
    Array.isArray(value.clarificationQuestions) &&
    value.clarificationQuestions.every(isClarificationQuestion) &&
    (!hasRelationships ||
      (Array.isArray(value.requirementRelationships) &&
        value.requirementRelationships.every(isRequirementRelationship)))
  )
}

function isAnalyzeRequestResponse(value: unknown): value is AnalyzeRequestResponse {
  return (
    isRecord(value) &&
    value.success === true &&
    typeof value.message === 'string' &&
    isRecord(value.data) &&
    isProjectAnalysis(value.data)
  )
}

function isApiErrorDetail(value: unknown): value is ApiErrorResponse['errors'][number] {
  return (
    isRecord(value) &&
    typeof value.code === 'string' &&
    typeof value.message === 'string'
  )
}

export function isApiErrorResponse(value: unknown): value is ApiErrorResponse {
  return (
    isRecord(value) &&
    value.success === false &&
    typeof value.message === 'string' &&
    Array.isArray(value.errors) &&
    value.errors.every(isApiErrorDetail)
  )
}

function getApiErrorMessage(payload: unknown, status: number): string {
  return isApiErrorResponse(payload)
    ? payload.errors.find((detail) => isNonEmptyString(detail.message))?.message ??
        (isNonEmptyString(payload.message)
          ? payload.message
          : `The request was rejected (HTTP ${status}).`)
    : isRecord(payload) && isNonEmptyString(payload.message)
      ? payload.message
      : `The request was rejected (HTTP ${status}).`
}

function requestFailure(error: unknown, signal: AbortSignal): ApiRequestError | null {
  if (signal.aborted) {
    return new ApiRequestError('The backend request timed out. Please try again.', 408)
  }
  if (error instanceof TypeError) {
    return new ApiRequestError(
      'Could not connect to the BriefReady backend. Check that the backend is running and try again.',
      0,
    )
  }
  return null
}

export async function requestApiJson<T>(
  endpoint: string,
  requestInit: RequestInit,
  isExpectedResponse: (value: unknown) => value is T,
  unexpectedResponseMessage: string,
  timeoutMs = DEFAULT_API_TIMEOUT_MS,
): Promise<T> {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs)

  try {
    let response: Response
    try {
      response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...requestInit,
        signal: controller.signal,
      })
    } catch (error) {
      const requestError = requestFailure(error, controller.signal)
      if (requestError) throw requestError
      throw error
    }

    let payload: unknown
    try {
      payload = await response.json()
    } catch (error) {
      if (controller.signal.aborted) {
        throw new ApiRequestError('The backend request timed out. Please try again.', 408)
      }
      if (error instanceof SyntaxError) {
        throw new ApiRequestError(
          `The server returned invalid JSON (HTTP ${response.status}).`,
          response.status,
        )
      }
      if (error instanceof TypeError) {
        throw new ApiRequestError(
          `The server response could not be read (HTTP ${response.status}).`,
          response.status,
        )
      }
      throw error
    }

    if (!response.ok) {
      throw new ApiRequestError(
        getApiErrorMessage(payload, response.status),
        response.status,
      )
    }

    if (!isExpectedResponse(payload)) {
      throw new ApiRequestError(unexpectedResponseMessage, response.status)
    }

    return payload
  } finally {
    clearTimeout(timeoutId)
  }
}

export async function requestApiFile(
  endpoint: string,
  requestInit: RequestInit,
  expectedMimeType: string,
  unexpectedResponseMessage: string,
  timeoutMs = DOCUMENT_EXPORT_TIMEOUT_MS,
): Promise<ApiFileResponse> {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs)

  try {
    let response: Response
    try {
      response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...requestInit,
        signal: controller.signal,
      })
    } catch (error) {
      const requestError = requestFailure(error, controller.signal)
      if (requestError) throw requestError
      throw error
    }

    if (!response.ok) {
      let payload: unknown = null
      try {
        payload = await response.json()
      } catch (error) {
        const requestError = requestFailure(error, controller.signal)
        if (requestError) throw requestError
      }
      throw new ApiRequestError(
        getApiErrorMessage(payload, response.status),
        response.status,
      )
    }

    const responseMimeType = response.headers
      .get('Content-Type')
      ?.split(';', 1)[0]
      ?.trim()
      .toLowerCase()
    if (responseMimeType !== expectedMimeType.toLowerCase()) {
      throw new ApiRequestError(unexpectedResponseMessage, response.status)
    }

    let blob: Blob
    try {
      blob = await response.blob()
    } catch (error) {
      const requestError = requestFailure(error, controller.signal)
      if (requestError) throw requestError
      if (error instanceof TypeError) {
        throw new ApiRequestError(
          'The downloaded document could not be read. Please try again.',
          response.status,
        )
      }
      throw error
    }
    if (blob.size === 0) {
      throw new ApiRequestError(unexpectedResponseMessage, response.status)
    }

    return {
      blob,
      contentDisposition: response.headers.get('Content-Disposition'),
    }
  } finally {
    clearTimeout(timeoutId)
  }
}

function isBackendHealthResponse(value: unknown): value is BackendHealthResponse {
  return (
    isRecord(value) &&
    hasExactKeys(value, ['success', 'message', 'data']) &&
    value.success === true &&
    typeof value.message === 'string' &&
    isRecord(value.data) &&
    hasExactKeys(value.data, ['status']) &&
    value.data.status === 'ok'
  )
}

export async function checkBackendHealth(): Promise<BackendHealthResponse> {
  return requestApiJson(
    '/health',
    {
      method: 'GET',
      headers: { Accept: 'application/json' },
    },
    isBackendHealthResponse,
    'The backend returned an unexpected health-check response.',
    HEALTH_CHECK_TIMEOUT_MS,
  )
}

export async function submitProjectRequest(
  projectDescription: string,
): Promise<AnalyzeRequestResponse> {
  return requestApiJson(
    '/analyze',
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ projectDescription }),
    },
    isAnalyzeRequestResponse,
    'The server returned an unexpected response.',
    ANALYSIS_API_TIMEOUT_MS,
  )
}

function isEvaluatedResolution(value: unknown): value is EvaluatedResolution {
  return (
    isRecord(value) &&
    hasExactKeys(value, [
      'id',
      'targetType',
      'originalText',
      'currentText',
      'originalClassification',
      'currentClassification',
      'verificationStatus',
      'promoted',
      'resolved',
      'userModified',
      'originalCategory',
      'currentCategory',
      'sourceQuote',
      'clarificationAnswer',
      'reason',
    ]) &&
    isNonEmptyString(value.id) &&
    typeof value.targetType === 'string' &&
    isNonEmptyString(value.originalText) &&
    isNonEmptyString(value.currentText) &&
    typeof value.promoted === 'boolean' &&
    typeof value.resolved === 'boolean' &&
    typeof value.userModified === 'boolean' &&
    isNonEmptyString(value.reason)
  )
}

function isRequirementResolutionResponse(
  value: unknown,
): value is RequirementResolutionResponse {
  return (
    isRecord(value) &&
    value.success === true &&
    typeof value.message === 'string' &&
    isRecord(value.data) &&
    hasExactKeys(value.data, ['resolution']) &&
    isEvaluatedResolution(value.data.resolution)
  )
}

export async function resolveRequirementOrDecision(payload: {
  projectDescription: string
  analysis: ProjectAnalysis
  targetId: string
  answer?: string
  editedText?: string
  category?: string
}): Promise<RequirementResolutionResponse> {
  return requestApiJson(
    '/requirements/resolve',
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    },
    isRequirementResolutionResponse,
    'The server returned an unexpected requirement resolution response.',
  )
}
