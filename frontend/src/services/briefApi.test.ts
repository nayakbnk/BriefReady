import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ProjectAnalysis, ProjectBrief } from '../types'

const apiBaseUrl = 'http://127.0.0.1:5000/api'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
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

function validBrief(): ProjectBrief {
  return {
    title: 'To be confirmed',
    overview: 'To be confirmed',
    objectives: [],
    confirmedRequirements: [],
    functionalRequirements: [],
    potentialDeliverables: [],
    constraints: [],
    deadlines: [],
    milestones: [],
    responsibilities: [],
    acceptanceCriteria: [],
    unclearRequirements: [],
    missingInformation: [],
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

describe('requestProjectBrief', () => {
  it('posts the original request and verified analysis to the brief endpoint', async () => {
    const projectDescription = '  Build a website for our small business.  '
    const analysis = validAnalysis()
    const projectBrief = validBrief()
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        success: true,
        message: 'Project brief generated successfully.',
        data: { projectBrief },
      }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const { requestProjectBrief } = await import('./briefApi')

    const response = await requestProjectBrief(projectDescription, analysis)

    expect(fetchMock).toHaveBeenCalledWith(
      `${apiBaseUrl}/brief`,
      expect.objectContaining({
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ projectDescription, analysis }),
      }),
    )
    expect(response.data.projectBrief).toEqual(projectBrief)
  })

  it('rejects a response with an invalid brief schema', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({
          success: true,
          message: 'Project brief generated successfully.',
          data: { projectBrief: { title: 'Missing required sections' } },
        }),
      ),
    )
    const { requestProjectBrief } = await import('./briefApi')

    await expect(requestProjectBrief('A sufficiently long request.', validAnalysis())).rejects
      .toMatchObject({
        name: 'ApiRequestError',
        message: 'The server returned an unexpected project brief response.',
      })
  })
})
