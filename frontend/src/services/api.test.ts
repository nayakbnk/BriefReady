import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ProjectAnalysis } from '../types'

const apiBaseUrl = 'http://127.0.0.1:5000/api'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

function validAnalysis(): ProjectAnalysis {
  return {
    projectOverview: 'A website is requested for a business.',
    confirmedRequirements: [
      {
        id: 'REQ-001',
        requirement: 'A website is requested.',
        evidence: 'Build a website for our business.',
        category: 'functional',
        status: 'confirmed',
        verification: {
          quoteFound: true,
          matchType: 'exact',
          interpretationSupported: true,
          matchedEvidence: 'Build a website for our business.',
          status: 'confirmed',
          reason: 'The source quotation is present and the requirement’s key terms are supported.',
        },
      },
    ],
    unclearRequirements: [],
    missingInformation: [],
    unverifiedRequirements: [],
    contradictions: [],
    constraints: [],
    deadlines: [],
    responsibilities: [],
    potentialDeliverables: [],
    clarificationQuestions: [],
  }
}

beforeEach(() => {
  vi.stubEnv('VITE_API_BASE_URL', apiBaseUrl)
  vi.resetModules()
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

describe('submitProjectRequest', () => {
  it('posts the original description and returns the validated analysis response', async () => {
    const projectDescription = '  Build a site for our studio, please. \n'
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        success: true,
        message: 'Project request analyzed successfully.',
        data: validAnalysis(),
      }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { submitProjectRequest } = await import('./api')

    const result = await submitProjectRequest(projectDescription)

    expect(fetchMock).toHaveBeenCalledWith(
      `${apiBaseUrl}/analyze`,
      expect.objectContaining({
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ projectDescription }),
      }),
    )
    expect(result.data).toEqual(validAnalysis())
  })

  it('rejects a successful response with an invalid analysis structure', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        success: true,
        message: 'Project request analyzed successfully.',
        data: { projectOverview: 'Missing required analysis sections.' },
      }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { submitProjectRequest } = await import('./api')

    await expect(
      submitProjectRequest('A valid project request description.'),
    ).rejects.toMatchObject({
      name: 'ApiRequestError',
      message: 'The server returned an unexpected response.',
    })
  })

  it('rejects a requirement marked confirmed without verified source evidence', async () => {
    const analysis = validAnalysis()
    analysis.confirmedRequirements[0].verification.quoteFound = false
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        success: true,
        message: 'Project request analyzed successfully.',
        data: analysis,
      }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { submitProjectRequest } = await import('./api')

    await expect(
      submitProjectRequest('Build a website for our business.'),
    ).rejects.toMatchObject({
      name: 'ApiRequestError',
      message: 'The server returned an unexpected response.',
    })
  })

  it('rejects contradiction verification with malformed evidence-match entries', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        success: true,
        message: 'Project request analyzed successfully.',
        data: {
          ...validAnalysis(),
          contradictions: [
            {
              id: 'CON-001',
              description: 'The requested dates conflict.',
              evidence: ['Launch by June 1.', 'Launch by June 15.'],
              reason: 'Two different launch dates are stated.',
              verification: {
                status: 'confirmed',
                interpretationSupported: true,
                evidenceMatches: [
                  {
                    quoteFound: true,
                    matchType: 'exact',
                    matchedEvidence: 'Launch by June 1.',
                  },
                  {
                    quoteFound: true,
                    matchType: 'normalized',
                  },
                ],
                reason: 'Both date statements occur in the request.',
              },
            },
          ],
        },
      }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { submitProjectRequest } = await import('./api')

    await expect(
      submitProjectRequest('The launch dates differ between the request sections.'),
    ).rejects.toMatchObject({
      name: 'ApiRequestError',
      message: 'The server returned an unexpected response.',
    })
  })

  it('accepts empty AI evidence only in the unverified section', async () => {
    const analysis = validAnalysis()
    analysis.unverifiedRequirements = [
      {
        id: 'REQ-002',
        sourceType: 'requirement',
        requirement: 'A website is required.',
        evidence: '',
        evidenceQuotes: null,
        category: 'functional',
        reason: 'The AI-provided quotation is empty or was not found in the original request.',
        status: 'unverified',
        verification: {
          quoteFound: false,
          matchType: 'none',
          interpretationSupported: false,
          matchedEvidence: null,
          status: 'unverified',
          reason: 'The AI-provided quotation is empty or was not found in the original request.',
        },
      },
    ]
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        success: true,
        message: 'Project request analyzed successfully.',
        data: analysis,
      }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { submitProjectRequest } = await import('./api')

    await expect(
      submitProjectRequest('Build a website for our business.'),
    ).resolves.toMatchObject({ data: analysis })
  })

  it('accepts analysis responses that include validated requirementRelationships', async () => {
    const analysis = {
      ...validAnalysis(),
      requirementRelationships: [
        {
          id: 'REL-001',
          sourceId: 'REQ-001',
          targetId: 'MIS-001',
          type: 'blocked_by_unresolved' as const,
          description: 'May depend on an unresolved audience decision.',
          certainty: 'uncertain' as const,
          evidence: null,
          status: 'uncertain' as const,
          verification: {
            quoteFound: false,
            matchType: 'none' as const,
            interpretationSupported: false,
            matchedEvidence: null,
            status: 'unverified' as const,
            reason: 'Both items reference the same topic.',
          },
        },
      ],
    }
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        success: true,
        message: 'Project request analyzed successfully.',
        data: analysis,
      }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { submitProjectRequest } = await import('./api')

    await expect(
      submitProjectRequest('Build a website for our business.'),
    ).resolves.toMatchObject({ data: analysis })
  })

  it('surfaces backend validation errors', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse(
        {
          success: false,
          message: 'projectDescription must contain at least 20 characters.',
          errors: [{
            code: 'PROJECT_DESCRIPTION_TOO_SHORT',
            message: 'projectDescription must contain at least 20 characters.',
          }],
        },
        400,
      ),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { submitProjectRequest } = await import('./api')

    await expect(submitProjectRequest('too short')).rejects.toMatchObject({
      name: 'ApiRequestError',
      status: 400,
      message: 'projectDescription must contain at least 20 characters.',
    })
  })

  it('reports network failures as actionable API errors', async () => {
    const fetchMock = vi.fn().mockRejectedValue(new TypeError('Network unavailable'))
    vi.stubGlobal('fetch', fetchMock)
    const { submitProjectRequest } = await import('./api')

    await expect(
      submitProjectRequest('A valid project request description.'),
    ).rejects.toMatchObject({
      name: 'ApiRequestError',
      status: 0,
      message: 'Could not connect to the BriefReady backend. Check that the backend is running and try again.',
    })
  })

  it('reports when the backend returns malformed JSON', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response('not json', {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      ),
    )
    const { submitProjectRequest } = await import('./api')

    await expect(
      submitProjectRequest('A valid project request description.'),
    ).rejects.toMatchObject({
      name: 'ApiRequestError',
      status: 200,
      message: 'The server returned invalid JSON (HTTP 200).',
    })
  })

  it('converts an aborted request into a timeout error', async () => {
    vi.useFakeTimers()
    const fetchMock = vi.fn(
      (_input: RequestInfo | URL, init?: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => {
            reject(new DOMException('Aborted', 'AbortError'))
          })
        }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { requestApiJson } = await import('./api')
    const request = requestApiJson(
      '/test',
      { method: 'GET' },
      (value: unknown): value is { success: true } =>
        typeof value === 'object' &&
        value !== null &&
        'success' in value &&
        value.success === true,
      'Unexpected test response.',
      10,
    )
    const rejected = expect(request).rejects.toMatchObject({
      name: 'ApiRequestError',
      status: 408,
      message: 'The backend request timed out. Please try again.',
    })

    await vi.advanceTimersByTimeAsync(10)
    await rejected
  })
})

describe('checkBackendHealth', () => {
  it('checks the backend health endpoint and validates its response', async () => {
    const healthResponse = {
      success: true,
      message: 'BriefReady API is healthy.',
      data: { status: 'ok' },
    }
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(healthResponse))
    vi.stubGlobal('fetch', fetchMock)
    const { checkBackendHealth } = await import('./api')

    await expect(checkBackendHealth()).resolves.toEqual(healthResponse)
    expect(fetchMock).toHaveBeenCalledWith(
      `${apiBaseUrl}/health`,
      expect.objectContaining({
        method: 'GET',
        headers: { Accept: 'application/json' },
      }),
    )
  })

  it('rejects malformed health-check responses', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ success: true })))
    const { checkBackendHealth } = await import('./api')

    await expect(checkBackendHealth()).rejects.toMatchObject({
      name: 'ApiRequestError',
      message: 'The backend returned an unexpected health-check response.',
    })
  })

  it.each([
    'https://briefready-uivz.onrender.com',
    'https://briefready-uivz.onrender.com/',
    'https://briefready-uivz.onrender.com/api',
    'https://briefready-uivz.onrender.com/api/',
  ])(
    'normalizes %s so requests target /api/health without duplicating /api',
    async (configuredUrl) => {
      vi.stubEnv('VITE_API_BASE_URL', configuredUrl)
      vi.resetModules()
      const fetchMock = vi.fn().mockResolvedValue(
        jsonResponse({
          success: true,
          message: 'API is running.',
          data: { status: 'ok' },
        }),
      )
      vi.stubGlobal('fetch', fetchMock)
      const { API_BASE_URL, checkBackendHealth } = await import('./api')

      await checkBackendHealth()

      expect(API_BASE_URL).toBe('https://briefready-uivz.onrender.com/api')
      expect(fetchMock).toHaveBeenCalledWith(
        'https://briefready-uivz.onrender.com/api/health',
        expect.any(Object),
      )
    },
  )

  it('allows cold-start health checks taking longer than 5 seconds to succeed', async () => {
    vi.useFakeTimers()
    const healthResponse = {
      success: true,
      message: 'API is running.',
      data: { status: 'ok' },
    }
    const fetchMock = vi.fn(
      (_input: RequestInfo | URL, init?: RequestInit) =>
        new Promise<Response>((resolve, reject) => {
          const timer = setTimeout(() => {
            resolve(jsonResponse(healthResponse))
          }, 19_000)
          init?.signal?.addEventListener('abort', () => {
            clearTimeout(timer)
            reject(new DOMException('Aborted', 'AbortError'))
          })
        }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { checkBackendHealth } = await import('./api')

    const pending = checkBackendHealth()
    await vi.advanceTimersByTimeAsync(19_000)
    await expect(pending).resolves.toEqual(healthResponse)
  })
})

describe('resolveRequirementOrDecision', () => {
  it('posts requirement resolution payload to /requirements/resolve', async () => {
    const responsePayload = {
      success: true,
      message: 'Requirement resolution evaluated.',
      data: {
        resolution: {
          id: 'UNC-001',
          targetType: 'unclear_requirement',
          originalText: 'Make it fast.',
          currentText: 'Respond within 2 seconds.',
          originalClassification: 'unclear',
          currentClassification: 'confirmed',
          verificationStatus: 'clarified_by_user',
          promoted: true,
          resolved: true,
          userModified: true,
          originalCategory: null,
          currentCategory: 'performance',
          sourceQuote: 'Make it fast.',
          clarificationAnswer: 'Respond within 2 seconds.',
          reason: 'Supported by clarification.',
        },
      },
    }
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(responsePayload))
    vi.stubGlobal('fetch', fetchMock)
    const { resolveRequirementOrDecision } = await import('./api')

    const result = await resolveRequirementOrDecision({
      projectDescription: 'Build a website and make it fast.',
      analysis: validAnalysis(),
      targetId: 'UNC-001',
      answer: 'Respond within 2 seconds.',
      editedText: 'Respond within 2 seconds.',
      category: 'performance',
    })

    expect(result).toEqual(responsePayload)
    expect(fetchMock).toHaveBeenCalledWith(
      `${apiBaseUrl}/requirements/resolve`,
      expect.objectContaining({ method: 'POST' }),
    )
  })
})
