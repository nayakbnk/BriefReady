// @vitest-environment jsdom

import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom'
import AnalyzePage from './AnalyzePage'
import ResultsPage from './ResultsPage'
import { BriefSessionProvider } from '../contexts/BriefSessionContext'
import { ApiRequestError, submitProjectRequest } from '../services/api'
import type { AnalyzeRequestResponse } from '../types'
import { SAMPLE_REQUEST } from '../utils/request'

const mocks = vi.hoisted(() => ({
  submitProjectRequest: vi.fn(),
}))

vi.mock('../services/api', () => ({
  isProjectAnalysis: (value: unknown): value is AnalyzeRequestResponse['data'] =>
    typeof value === 'object' &&
    value !== null &&
    'projectOverview' in value &&
    'confirmedRequirements' in value,
  ApiRequestError: class ApiRequestError extends Error {
    constructor(
      message: string,
      readonly status: number,
    ) {
      super(message)
      this.name = 'ApiRequestError'
    }
  },
  submitProjectRequest: mocks.submitProjectRequest,
}))

function renderAnalyzePage() {
  return render(
    <BriefSessionProvider>
      <MemoryRouter initialEntries={['/analyze']}>
        <Routes>
          <Route
            path="/analyze"
            element={
              <>
                <AnalyzePage />
                <Link to="/results">Leave analysis page</Link>
              </>
            }
          />
          <Route
            path="/results"
            element={
              <>
                <ResultsPage />
                <Link to="/results">Show session results</Link>
                <Link to="/analyze">Open another analysis</Link>
              </>
            }
          />
        </Routes>
      </MemoryRouter>
    </BriefSessionProvider>,
  )
}

function getDescriptionField(): HTMLTextAreaElement {
  return screen.getByRole<HTMLTextAreaElement>('textbox', {
    name: 'Client project request',
  })
}

function successResponse(): AnalyzeRequestResponse {
  return {
    success: true,
    message: 'Project request analyzed successfully.',
    data: {
      projectOverview: 'A professional website is requested for a business.',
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
      unverifiedRequirements: [
        {
          id: 'REQ-002',
          sourceType: 'requirement',
          requirement: 'A mobile app is required.',
          evidence: 'A mobile app is required.',
          evidenceQuotes: null,
          category: 'functional',
          reason: 'The AI-provided quotation was not found in the original request.',
          status: 'unverified',
          verification: {
            quoteFound: false,
            matchType: 'none',
            interpretationSupported: false,
            matchedEvidence: null,
            status: 'unverified',
            reason: 'The AI-provided quotation was not found in the original request.',
          },
        },
      ],
      contradictions: [],
      constraints: [],
      deadlines: [],
      responsibilities: [],
      potentialDeliverables: [],
      clarificationQuestions: [],
    },
  }
}

afterEach(cleanup)

beforeEach(() => {
  vi.resetAllMocks()
})

describe('AnalyzePage', () => {
  it('fills the textarea with the exact sample request', () => {
    renderAnalyzePage()

    fireEvent.click(screen.getByRole('button', { name: 'Use sample request' }))

    expect(getDescriptionField().value).toBe(
      'Build a modern website for my business quickly. It should look professional and be easy to use.',
    )
    expect(getDescriptionField().value).toBe(SAMPLE_REQUEST)
  })

  it('clears the textarea and feedback', () => {
    renderAnalyzePage()
    fireEvent.click(screen.getByRole('button', { name: 'Use sample request' }))

    fireEvent.click(screen.getByRole('button', { name: 'Clear' }))

    expect(getDescriptionField().value).toBe('')
  })

  it('does not submit invalid input', () => {
    renderAnalyzePage()

    fireEvent.click(screen.getByRole('button', { name: 'Analyse request' }))

    expect(screen.getByText('Add the client’s project request before continuing.')).toBeTruthy()
    expect(submitProjectRequest).not.toHaveBeenCalled()
  })

  it('shows backend errors and preserves the exact entered request', async () => {
    const originalRequest = '  Build a site for our studio, please. \n'
    vi.mocked(submitProjectRequest).mockRejectedValue(
      new ApiRequestError('projectDescription must contain at least 20 characters.', 400),
    )
    renderAnalyzePage()
    fireEvent.change(getDescriptionField(), { target: { value: originalRequest } })

    fireEvent.click(screen.getByRole('button', { name: 'Analyse request' }))

    expect(await screen.findByRole('alert')).toBeTruthy()
    expect(screen.getByRole('alert').textContent).toContain(
      'projectDescription must contain at least 20 characters.',
    )
    expect(getDescriptionField().value).toBe(originalRequest)
    expect(submitProjectRequest).toHaveBeenCalledWith(originalRequest)
  })

  it('shows loading, prevents duplicate submissions, and confirms only after success', async () => {
    let resolveRequest!: (response: AnalyzeRequestResponse) => void
    const pendingRequest = new Promise<AnalyzeRequestResponse>((resolve) => {
      resolveRequest = resolve
    })
    vi.mocked(submitProjectRequest).mockReturnValue(pendingRequest)
    renderAnalyzePage()
    fireEvent.change(getDescriptionField(), {
      target: { value: 'Build a clear website brief for our small studio.' },
    })
    const submitButton = screen.getByRole('button', { name: 'Analyse request' })
    const form = submitButton.closest('form')
    if (!(form instanceof HTMLFormElement)) {
      throw new Error('Analyse request form was not found.')
    }

    fireEvent.submit(form)
    fireEvent.submit(form)

    expect(submitProjectRequest).toHaveBeenCalledTimes(1)
    expect(screen.getByText('Analysing the project request…')).toBeTruthy()
    expect(screen.queryByText('Project request analyzed successfully.')).toBeNull()

    await act(async () => {
      resolveRequest(successResponse())
    })

    expect(await screen.findByText('Project request analyzed successfully.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Review analysis' }))
    expect(
      await screen.findByText('A professional website is requested for a business.'),
    ).toBeTruthy()
    expect(screen.getByText('Verification note:')).toBeTruthy()
    expect(screen.getByText('Unverified AI findings')).toBeTruthy()
    expect(screen.getByRole('heading', { name: 'A mobile app is required.' })).toBeTruthy()
  })

  it('retains a completed analysis if the user navigates away while the request is pending', async () => {
    let resolveRequest!: (response: AnalyzeRequestResponse) => void
    vi.mocked(submitProjectRequest).mockReturnValue(
      new Promise<AnalyzeRequestResponse>((resolve) => {
        resolveRequest = resolve
      }),
    )
    renderAnalyzePage()
    fireEvent.change(getDescriptionField(), {
      target: { value: 'Build a clear website brief for our small studio.' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Analyse request' }))
    fireEvent.click(screen.getByRole('link', { name: 'Leave analysis page' }))
    expect(await screen.findByRole('heading', { name: 'No analysis available' })).toBeTruthy()

    await act(async () => {
      resolveRequest(successResponse())
    })

    expect(
      await screen.findByText('A professional website is requested for a business.'),
    ).toBeTruthy()
  })

  it('does not let an older in-flight response replace a newer analysis', async () => {
    let resolveOlderRequest!: (response: AnalyzeRequestResponse) => void
    const olderRequest = new Promise<AnalyzeRequestResponse>((resolve) => {
      resolveOlderRequest = resolve
    })
    const newerResponse = successResponse()
    newerResponse.data.projectOverview = 'The newer analysis remains active.'
    vi.mocked(submitProjectRequest)
      .mockReturnValueOnce(olderRequest)
      .mockResolvedValueOnce(newerResponse)
    renderAnalyzePage()

    fireEvent.change(getDescriptionField(), {
      target: { value: 'Build a clear website brief for our small studio.' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Analyse request' }))
    fireEvent.click(screen.getByRole('link', { name: 'Leave analysis page' }))
    fireEvent.click(screen.getByRole('link', { name: 'Open another analysis' }))
    fireEvent.change(getDescriptionField(), {
      target: { value: 'Build a different website for our design studio.' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Analyse request' }))
    expect(await screen.findByText('Project request analyzed successfully.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Review analysis' }))
    expect(await screen.findByText('The newer analysis remains active.')).toBeTruthy()

    await act(async () => {
      resolveOlderRequest(successResponse())
    })
    fireEvent.click(screen.getByRole('link', { name: 'Show session results' }))

    expect(await screen.findByText('The newer analysis remains active.')).toBeTruthy()
  })
})
