// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import App from '../App'
import { BriefSessionProvider } from '../contexts/BriefSessionContext'
import type {
  AnalyzeRequestResponse,
  ClientClarificationQuestion,
  GeneratedClarificationQuestionsResponse,
  GeneratedDeliverablesResponse,
  ProjectAnalysis,
  ProjectBrief,
  ProjectBriefResponse,
} from '../types'

const mocks = vi.hoisted(() => ({
  checkBackendHealth: vi.fn(),
  submitProjectRequest: vi.fn(),
  requestProjectBrief: vi.fn(),
  requestDeliverables: vi.fn(),
  requestClarificationQuestions: vi.fn(),
}))

vi.mock('../services/api', () => ({
  ApiRequestError: class ApiRequestError extends Error {
    constructor(
      message: string,
      readonly status: number,
    ) {
      super(message)
      this.name = 'ApiRequestError'
    }
  },
  checkBackendHealth: mocks.checkBackendHealth,
  isProjectAnalysis: (value: unknown): value is ProjectAnalysis =>
    typeof value === 'object' &&
    value !== null &&
    'projectOverview' in value &&
    'confirmedRequirements' in value,
  submitProjectRequest: mocks.submitProjectRequest,
}))

vi.mock('../services/briefApi', () => ({
  requestProjectBrief: mocks.requestProjectBrief,
}))

vi.mock('../services/analysisArtifactsApi', () => ({
  requestDeliverables: mocks.requestDeliverables,
  requestClarificationQuestions: mocks.requestClarificationQuestions,
}))

const firstDescription =
  'Build a website for our small business and include contact details.'
const secondDescription =
  'Build a mobile-friendly website for a local design studio.'

function analysis(
  overview: string,
  requirement: string,
  evidence: string,
): ProjectAnalysis {
  return {
    projectOverview: overview,
    confirmedRequirements: [
      {
        id: 'REQ-001',
        requirement,
        evidence,
        category: 'functional',
        status: 'confirmed',
        verification: {
          quoteFound: true,
          matchType: 'exact',
          interpretationSupported: true,
          matchedEvidence: evidence,
          status: 'confirmed',
          reason: 'The quotation supports the confirmed requirement.',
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

function analysisResponse(data: ProjectAnalysis): AnalyzeRequestResponse {
  return {
    success: true,
    message: 'Project request analyzed successfully.',
    data,
  }
}

function brief(title: string, requirement: string, evidence: string): ProjectBrief {
  const confirmedItem = {
    id: 'brief-REQ-001',
    sourceId: 'REQ-001',
    text: requirement,
    status: 'confirmed' as const,
    evidence,
    note: null,
  }
  return {
    title,
    overview: 'A project scope based on verified source information.',
    objectives: [],
    confirmedRequirements: [confirmedItem],
    functionalRequirements: [{ ...confirmedItem }],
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

function briefResponse(projectBrief: ProjectBrief): ProjectBriefResponse {
  return {
    success: true,
    message: 'Project brief generated successfully.',
    data: { projectBrief },
  }
}

function question(): ClientClarificationQuestion {
  return {
    id: 'Q-001',
    question: 'What budget has been allocated for this project?',
    priority: 'high',
    reason: 'The project budget is not stated.',
    relatedRequirementId: null,
    relatedField: 'Budget',
    sourceType: 'missing_information',
    evidence: null,
  }
}

beforeEach(() => {
  vi.resetAllMocks()
  mocks.checkBackendHealth.mockResolvedValue({
    success: true,
    message: 'API is running.',
    data: { status: 'ok' },
  })

  const firstAnalysis = analysis(
    'A website project for a small business.',
    'Build a website.',
    'Build a website',
  )
  const secondAnalysis = analysis(
    'A website project for a design studio.',
    'Build a mobile-friendly website.',
    'Build a mobile-friendly website',
  )
  mocks.submitProjectRequest
    .mockResolvedValueOnce(analysisResponse(firstAnalysis))
    .mockRejectedValueOnce(new Error('Backend is unavailable.'))
    .mockResolvedValueOnce(analysisResponse(secondAnalysis))

  mocks.requestProjectBrief
    .mockResolvedValueOnce(briefResponse(brief('Generated project brief', 'Build a website.', 'Build a website')))
    .mockResolvedValueOnce(
      briefResponse(
        brief(
          'New generated brief',
          'Build a mobile-friendly website.',
          'Build a mobile-friendly website',
        ),
      ),
    )

  const firstDeliverable: GeneratedDeliverablesResponse['data']['deliverables'][number] = {
    id: 'DEL-001',
    title: 'Build a website.',
    description: '',
    sourceRequirementId: 'REQ-001',
    evidence: 'Build a website',
    status: 'pending',
    source: 'generated',
  }
  const secondDeliverable: GeneratedDeliverablesResponse['data']['deliverables'][number] = {
    ...firstDeliverable,
    title: 'Build a mobile-friendly website.',
    evidence: 'Build a mobile-friendly website',
  }
  const firstDeliverablesResponse: GeneratedDeliverablesResponse = {
    success: true,
    message: 'Deliverables checklist generated successfully.',
    data: { deliverables: [firstDeliverable] },
  }
  const secondDeliverablesResponse: GeneratedDeliverablesResponse = {
    ...firstDeliverablesResponse,
    data: { deliverables: [secondDeliverable] },
  }
  mocks.requestDeliverables
    .mockResolvedValueOnce(firstDeliverablesResponse)
    .mockResolvedValueOnce(secondDeliverablesResponse)

  const firstQuestionsResponse: GeneratedClarificationQuestionsResponse = {
    success: true,
    message: 'Clarification questions generated successfully.',
    data: { questions: [question()] },
  }
  const secondQuestionsResponse: GeneratedClarificationQuestionsResponse = {
    ...firstQuestionsResponse,
    data: { questions: [] },
  }
  mocks.requestClarificationQuestions
    .mockResolvedValueOnce(firstQuestionsResponse)
    .mockResolvedValueOnce(secondQuestionsResponse)
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

describe('complete workflow integration', () => {
  it('retains user edits across routes, preserves state on failure, and replaces artifacts after a new analysis succeeds', async () => {
    const confirmMock = vi.spyOn(window, 'confirm').mockReturnValue(true)
    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <BriefSessionProvider>
          <App />
        </BriefSessionProvider>
      </MemoryRouter>,
    )

    fireEvent.click(screen.getByRole('link', { name: 'Analyse a request' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'Client project request' }), {
      target: { value: firstDescription },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Analyse request' }))
    expect(await screen.findByRole('status')).toBeTruthy()
    fireEvent.click(await screen.findByRole('button', { name: 'Review analysis' }))
    expect(await screen.findByText('A website project for a small business.')).toBeTruthy()

    fireEvent.click(screen.getByRole('link', { name: 'Project Brief' }))
    const briefTitle = await screen.findByRole('textbox', { name: 'Brief title' })
    fireEvent.change(briefTitle, { target: { value: 'Client-edited brief title' } })

    fireEvent.click(screen.getByRole('link', { name: 'Deliverables' }))
    const deliverableCheckbox = await screen.findByRole('checkbox', {
      name: 'Mark Build a website. complete',
    })
    fireEvent.click(deliverableCheckbox)

    fireEvent.click(screen.getByRole('link', { name: 'Client Questions' }))
    const resolvedCheckbox = await screen.findByRole('checkbox', { name: 'Mark resolved' })
    fireEvent.click(resolvedCheckbox)
    const note = screen.getByRole('textbox', { name: 'Note for Q-001' })
    fireEvent.change(note, { target: { value: 'Discuss with the client.' } })

    fireEvent.click(screen.getByRole('link', { name: 'Project Brief' }))
    expect(await screen.findByRole('textbox', { name: 'Brief title' })).toHaveProperty(
      'value',
      'Client-edited brief title',
    )
    fireEvent.click(screen.getByRole('link', { name: 'Deliverables' }))
    expect(
      await screen.findByRole('checkbox', { name: 'Mark Build a website. complete' }),
    ).toHaveProperty('checked', true)
    fireEvent.click(screen.getByRole('link', { name: 'Client Questions' }))
    expect(await screen.findByRole('checkbox', { name: 'Mark resolved' })).toHaveProperty(
      'checked',
      true,
    )
    expect(screen.getByRole('textbox', { name: 'Note for Q-001' })).toHaveProperty(
      'value',
      'Discuss with the client.',
    )

    fireEvent.click(screen.getByRole('link', { name: 'Analyse Request' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'Client project request' }), {
      target: { value: 'Build another website for the studio.' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Analyse request' }))
    expect(confirmMock).toHaveBeenCalledTimes(1)
    expect(await screen.findByRole('alert')).toBeTruthy()

    fireEvent.click(screen.getByRole('link', { name: 'Analysis Results' }))
    expect(await screen.findByText('A website project for a small business.')).toBeTruthy()
    fireEvent.click(screen.getByRole('link', { name: 'Project Brief' }))
    expect(await screen.findByRole('textbox', { name: 'Brief title' })).toHaveProperty(
      'value',
      'Client-edited brief title',
    )

    fireEvent.click(screen.getByRole('link', { name: 'Analyse Request' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'Client project request' }), {
      target: { value: secondDescription },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Analyse request' }))
    expect(confirmMock).toHaveBeenCalledTimes(2)
    fireEvent.click(await screen.findByRole('button', { name: 'Review analysis' }))
    expect(await screen.findByText('A website project for a design studio.')).toBeTruthy()

    fireEvent.click(screen.getByRole('link', { name: 'Project Brief' }))
    expect(await screen.findByRole('textbox', { name: 'Brief title' })).toHaveProperty(
      'value',
      'New generated brief',
    )
    fireEvent.click(screen.getByRole('link', { name: 'Deliverables' }))
    expect(
      await screen.findByRole('heading', { name: 'Build a mobile-friendly website.' }),
    ).toBeTruthy()
    expect(screen.queryByRole('heading', { name: 'Build a website.' })).toBeNull()
    fireEvent.click(screen.getByRole('link', { name: 'Client Questions' }))
    expect(
      await screen.findByRole('heading', { name: 'No clarification questions needed' }),
    ).toBeTruthy()

    expect(mocks.submitProjectRequest).toHaveBeenCalledTimes(3)
    expect(mocks.requestProjectBrief).toHaveBeenCalledTimes(2)
    expect(mocks.requestDeliverables).toHaveBeenCalledTimes(2)
    expect(mocks.requestClarificationQuestions).toHaveBeenCalledTimes(2)
  })
})
