// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { useEffect, type ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { BriefSessionProvider, useBriefSession } from '../contexts/BriefSessionContext'
import type {
  GeneratedDeliverablesResponse,
  ProjectAnalysis,
} from '../types'
import DeliverablesPage from './DeliverablesPage'

const mocks = vi.hoisted(() => ({
  requestDeliverables: vi.fn(),
}))

vi.mock('../services/analysisArtifactsApi', () => ({
  requestDeliverables: mocks.requestDeliverables,
}))

const source = 'Build a website for our small business.'
const analysis: ProjectAnalysis = {
  projectOverview: 'A website project.',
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

const generatedItem: GeneratedDeliverablesResponse['data']['deliverables'][number] = {
  id: 'DEL-001',
  title: 'Build a website',
  description: '',
  sourceRequirementId: 'REQ-001',
  evidence: 'Build a website',
  status: 'pending',
  source: 'generated',
}

function SeedSession({ children }: { children: ReactNode }) {
  const { setAnalysis } = useBriefSession()
  useEffect(() => {
    setAnalysis(source, analysis)
  }, [setAnalysis])
  return children
}

function GeneratedStateProbe() {
  const { generatedDeliverables } = useBriefSession()
  return (
    <output data-testid="generated-deliverables">
      {JSON.stringify(generatedDeliverables)}
    </output>
  )
}

function renderDeliverablesPage(withAnalysis = true) {
  return render(
    <BriefSessionProvider>
      <MemoryRouter initialEntries={['/deliverables']}>
        {withAnalysis ? (
          <SeedSession>
            <Routes>
              <Route
                path="/deliverables"
                element={
                  <>
                    <DeliverablesPage />
                    <GeneratedStateProbe />
                  </>
                }
              />
            </Routes>
          </SeedSession>
        ) : (
          <Routes>
            <Route path="/deliverables" element={<DeliverablesPage />} />
          </Routes>
        )}
      </MemoryRouter>
    </BriefSessionProvider>,
  )
}

beforeEach(() => {
  vi.resetAllMocks()
  const response: GeneratedDeliverablesResponse = {
    success: true,
    message: 'Deliverables checklist generated successfully.',
    data: { deliverables: [generatedItem] },
  }
  mocks.requestDeliverables.mockResolvedValue(response)
})

afterEach(cleanup)

describe('DeliverablesPage', () => {
  it('shows an empty state and does not request deliverables without analysis', () => {
    renderDeliverablesPage(false)

    expect(screen.getByRole('heading', { name: 'No analysis available' })).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Analyse a request' })).toBeTruthy()
    expect(mocks.requestDeliverables).not.toHaveBeenCalled()
  })

  it('calculates progress and keeps generated entries separate from user edits', async () => {
    renderDeliverablesPage()

    const checkbox = await screen.findByRole('checkbox', {
      name: 'Mark Build a website complete',
    })
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('0')

    fireEvent.click(checkbox)
    await waitFor(() =>
      expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('100'),
    )
    expect(JSON.parse(screen.getByTestId('generated-deliverables').textContent ?? '[]')).toEqual([
      generatedItem,
    ])

    fireEvent.change(screen.getByRole('textbox', { name: 'Item title' }), {
      target: { value: 'Prepare launch checklist' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Add user item' }))

    const userTitle = screen.getByRole('textbox', { name: /Edit user-added item USER-DEL-/ })
    fireEvent.change(userTitle, { target: { value: 'Review final copy' } })
    expect(userTitle).toHaveProperty('value', 'Review final copy')
    fireEvent.click(screen.getByRole('button', { name: /Remove user-added item USER-DEL-/ }))

    expect(screen.getByRole('heading', { name: 'Build a website' })).toBeTruthy()
    expect(screen.getByText('Supporting evidence from the original request')).toBeTruthy()
    expect(JSON.parse(screen.getByTestId('generated-deliverables').textContent ?? '[]')).toEqual([
      generatedItem,
    ])
  })

  it('shows an empty state when no confirmed deliverables are generated', async () => {
    const response: GeneratedDeliverablesResponse = {
      success: true,
      message: 'Deliverables checklist generated successfully.',
      data: { deliverables: [] },
    }
    mocks.requestDeliverables.mockResolvedValue(response)
    renderDeliverablesPage()

    expect(await screen.findByRole('heading', { name: 'No confirmed deliverables' })).toBeTruthy()
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('0')
  })

  it('copies the complete checklist', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText },
    })
    renderDeliverablesPage()
    await screen.findByRole('heading', { name: 'Build a website' })

    fireEvent.click(screen.getByRole('button', { name: 'Copy checklist' }))

    await waitFor(() => expect(writeText).toHaveBeenCalledTimes(1))
    expect(writeText.mock.calls[0][0]).toContain('Source: verified requirement REQ-001')
    expect(writeText.mock.calls[0][0]).toContain('Evidence: “Build a website”')
    expect(screen.getByText('Checklist copied to clipboard.')).toBeTruthy()
  })
})
