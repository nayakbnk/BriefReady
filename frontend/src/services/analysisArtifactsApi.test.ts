import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ProjectAnalysis } from '../types'

const apiBaseUrl = 'http://127.0.0.1:5000/api'

function jsonResponse(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

function validAnalysis(): ProjectAnalysis {
  return {
    projectOverview: 'A website is requested.',
    confirmedRequirements: [],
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
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

describe('analysis artifact API requests', () => {
  it('posts the original request and verified analysis to the deliverables endpoint', async () => {
    const projectDescription = 'Build a website for our small business.'
    const analysis = validAnalysis()
    const response = {
      success: true,
      message: 'Deliverables generated successfully.',
      data: {
        deliverables: [
          {
            id: 'DEL-001',
            title: 'Build a website',
            description: '',
            sourceRequirementId: 'REQ-001',
            evidence: 'Build a website',
            status: 'pending',
            source: 'generated',
          },
        ],
      },
    }
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(response))
    vi.stubGlobal('fetch', fetchMock)
    const { requestDeliverables } = await import('./analysisArtifactsApi')

    await expect(requestDeliverables(projectDescription, analysis)).resolves.toEqual(response)

    expect(fetchMock).toHaveBeenCalledWith(
      `${apiBaseUrl}/deliverables`,
      expect.objectContaining({
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ projectDescription, analysis }),
      }),
    )
  })

  it('posts the original request and verified analysis to the questions endpoint', async () => {
    const projectDescription = 'Build a website for our small business.'
    const analysis = validAnalysis()
    const response = {
      success: true,
      message: 'Clarification questions generated successfully.',
      data: {
        questions: [
          {
            id: 'Q-001',
            question: 'What budget has been allocated for this project?',
            priority: 'high',
            reason: 'The project budget is not stated.',
            relatedRequirementId: null,
            relatedField: 'Budget',
            sourceType: 'missing_information',
            evidence: null,
          },
        ],
      },
    }
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(response))
    vi.stubGlobal('fetch', fetchMock)
    const { requestClarificationQuestions } = await import('./analysisArtifactsApi')

    await expect(
      requestClarificationQuestions(projectDescription, analysis),
    ).resolves.toEqual(response)

    expect(fetchMock).toHaveBeenCalledWith(
      `${apiBaseUrl}/questions`,
      expect.objectContaining({
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ projectDescription, analysis }),
      }),
    )
  })

  it('rejects artifact responses that do not match their endpoint schema', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse({ success: true })))
    const { requestDeliverables } = await import('./analysisArtifactsApi')

    await expect(
      requestDeliverables('A valid project request.', validAnalysis()),
    ).rejects.toMatchObject({
      name: 'ApiRequestError',
      message: 'The server returned an unexpected deliverables response.',
    })
  })
})
