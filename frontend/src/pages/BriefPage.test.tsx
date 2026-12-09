// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { useEffect, type ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom'
import { BriefSessionProvider, useBriefSession } from '../contexts/BriefSessionContext'
import type {
  ClientClarificationQuestion,
  DeliverableChecklistItem,
  ProjectAnalysis,
  ProjectBrief,
} from '../types'
import BriefPage from './BriefPage'

const mocks = vi.hoisted(() => ({
  requestProjectBrief: vi.fn(),
  requestDeliverables: vi.fn(),
  requestClarificationQuestions: vi.fn(),
  exportProjectDocument: vi.fn(),
}))

vi.mock('../services/briefApi', () => ({
  requestProjectBrief: mocks.requestProjectBrief,
}))

vi.mock('../services/documentExportApi', () => ({
  exportProjectDocument: mocks.exportProjectDocument,
}))

vi.mock('../services/analysisArtifactsApi', () => ({
  requestDeliverables: mocks.requestDeliverables,
  requestClarificationQuestions: mocks.requestClarificationQuestions,
}))

const source = 'Build a website for our business and include contact details.'

const analysis: ProjectAnalysis = {
  projectOverview: 'A website for a business.',
  confirmedRequirements: [
    {
      id: 'REQ-001',
      requirement: 'A website is requested.',
      evidence: 'Build a website',
      category: 'functional',
      status: 'confirmed',
      verification: {
        quoteFound: true,
        matchType: 'exact',
        interpretationSupported: true,
        matchedEvidence: 'Build a website',
        status: 'confirmed',
        reason: 'Source evidence is present.',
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

const generatedDeliverables: DeliverableChecklistItem[] = [
  {
    id: 'DEL-001',
    title: 'A website is requested.',
    description: '',
    sourceRequirementId: 'REQ-001',
    evidence: 'Build a website',
    status: 'pending',
    source: 'generated',
  },
]

const generatedQuestions: ClientClarificationQuestion[] = [
  {
    id: 'Q-001',
    question: 'Who is the intended target audience?',
    priority: 'high',
    reason: 'The original request does not provide a value for target audience.',
    relatedRequirementId: null,
    relatedField: 'target audience',
    sourceType: 'missing_information',
    evidence: null,
  },
]

function item(
  id: string,
  text: string,
  status: 'confirmed' | 'unclear' | 'potential' | 'missing' = 'missing',
  evidence: string | null = null,
) {
  return {
    id,
    sourceId: null,
    text,
    status,
    evidence,
    note: null,
  }
}

function generatedBrief(): ProjectBrief {
  return {
    title: 'To be confirmed',
    overview: 'Verified request scope: A website is requested.',
    objectives: [item('brief-objective-tbc', 'To be confirmed')],
    confirmedRequirements: [
      item('brief-REQ-001', 'A website is requested.', 'confirmed', 'Build a website'),
    ],
    functionalRequirements: [
      item('brief-REQ-001', 'A website is requested.', 'confirmed', 'Build a website'),
    ],
    potentialDeliverables: [],
    constraints: [],
    deadlines: [],
    milestones: [item('brief-milestone-tbc', 'To be confirmed')],
    responsibilities: [],
    acceptanceCriteria: [item('brief-acceptance-tbc', 'To be confirmed')],
    unclearRequirements: [],
    missingInformation: [],
  }
}

function SeedSession({
  children,
  withQuestionState = false,
  withArtifacts = true,
}: {
  children: ReactNode
  withQuestionState?: boolean
  withArtifacts?: boolean
}) {
  const {
    setAnalysis,
    setGeneratedDeliverables,
    setGeneratedClarificationQuestions,
    updateClarificationQuestionState,
  } = useBriefSession()
  useEffect(() => {
    setAnalysis(source, analysis)
    if (withArtifacts) {
      setGeneratedDeliverables(generatedDeliverables)
      setGeneratedClarificationQuestions(generatedQuestions)
    }
    if (withQuestionState) {
      updateClarificationQuestionState('Q-001', {
        resolved: true,
        note: 'Client will confirm before kickoff.',
      })
    }
  }, [
    setAnalysis,
    setGeneratedDeliverables,
    setGeneratedClarificationQuestions,
    updateClarificationQuestionState,
    withArtifacts,
    withQuestionState,
  ])
  return children
}

function renderBriefPage(
  withAnalysis = true,
  withQuestionState = false,
  withArtifacts = true,
) {
  return render(
    <BriefSessionProvider>
      <MemoryRouter initialEntries={['/brief']}>
        {withAnalysis && (
          <SeedSession
            withQuestionState={withQuestionState}
            withArtifacts={withArtifacts}
          >
            <Routes>
              <Route path="/brief" element={<BriefPage />} />
              <Route
                path="/results"
                element={<Link to="/brief">Reopen brief</Link>}
              />
            </Routes>
          </SeedSession>
        )}
        {!withAnalysis && (
          <Routes>
            <Route path="/brief" element={<BriefPage />} />
          </Routes>
        )}
      </MemoryRouter>
    </BriefSessionProvider>,
  )
}

beforeEach(() => {
  vi.resetAllMocks()
  mocks.exportProjectDocument.mockResolvedValue(undefined)
  mocks.requestDeliverables.mockResolvedValue({
    success: true,
    message: 'Checklist generated.',
    data: { deliverables: generatedDeliverables },
  })
  mocks.requestClarificationQuestions.mockResolvedValue({
    success: true,
    message: 'Questions generated.',
    data: { questions: generatedQuestions },
  })
  mocks.requestProjectBrief.mockResolvedValue({
    success: true,
    message: 'Project brief generated successfully.',
    data: { projectBrief: generatedBrief() },
  })
})

afterEach(cleanup)

describe('BriefPage', () => {
  it('shows an empty state and does not request a brief without analysis', () => {
    renderBriefPage(false)

    expect(screen.getByRole('heading', { name: 'No analysis available' })).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Analyse a request' })).toBeTruthy()
    expect(mocks.requestProjectBrief).not.toHaveBeenCalled()
  })

  it('edits a section and resets it to the generated version', async () => {
    renderBriefPage()
    let title = await screen.findByRole('textbox', { name: 'Brief title' })

    fireEvent.change(title, { target: { value: 'Studio website project' } })
    expect(screen.getByText('Unsaved edits')).toBeTruthy()
    const unloadEvent = new Event('beforeunload', { cancelable: true })
    window.dispatchEvent(unloadEvent)
    expect(unloadEvent.defaultPrevented).toBe(true)

    fireEvent.click(screen.getByRole('link', { name: 'Return to verified analysis' }))
    fireEvent.click(await screen.findByRole('link', { name: 'Reopen brief' }))
    title = await screen.findByRole('textbox', { name: 'Brief title' })
    expect(title).toHaveProperty('value', 'Studio website project')

    fireEvent.click(screen.getByRole('button', { name: 'Reset brief title' }))
    await waitFor(() => expect(title).toHaveProperty('value', 'To be confirmed'))
    expect(screen.getByText('Generated brief')).toBeTruthy()
  })

  it('adds and removes user-created list entries without changing generated entries', async () => {
    renderBriefPage()
    await screen.findByRole('textbox', { name: 'Objectives item 1' })

    fireEvent.click(screen.getByRole('button', { name: 'Add objectives item' }))
    const addedItem = screen.getByRole('textbox', { name: 'Objectives item 2' })
    fireEvent.change(addedItem, { target: { value: 'Confirm the intended outcome.' } })
    expect(addedItem).toHaveProperty('value', 'Confirm the intended outcome.')

    fireEvent.click(
      screen.getByRole('button', { name: 'Remove user-added objectives item 2' }),
    )
    expect(screen.queryByRole('textbox', { name: 'Objectives item 2' })).toBeNull()
    expect(screen.getByRole('textbox', { name: 'Objectives item 1' })).toBeTruthy()
  })

  it('copies the complete brief including evidence references', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText },
    })
    renderBriefPage()
    await screen.findByRole('textbox', { name: 'Brief title' })

    fireEvent.click(screen.getByRole('button', { name: 'Copy entire brief' }))

    await waitFor(() => expect(writeText).toHaveBeenCalledTimes(1))
    expect(writeText.mock.calls[0][0]).toContain('## Confirmed requirements')
    expect(writeText.mock.calls[0][0]).toContain('Evidence: “Build a website”')
    expect(screen.getByRole('status').textContent).toContain('Brief copied')
  })

  it('exports the current edited brief and session checklist and question state', async () => {
    renderBriefPage(true, true)
    const title = await screen.findByRole('textbox', { name: 'Brief title' })
    fireEvent.change(title, { target: { value: 'Studio website project' } })

    fireEvent.click(screen.getByRole('button', { name: 'Download project brief as PDF' }))

    await waitFor(() => expect(mocks.exportProjectDocument).toHaveBeenCalledTimes(1))
    const [format, payload] = mocks.exportProjectDocument.mock.calls[0]
    expect(format).toBe('pdf')
    expect(payload.projectDescription).toBe(source)
    expect(payload.brief.title).toBe('Studio website project')
    expect(payload.deliverables[0].status).toBe('pending')
    expect(payload.questions[0].resolved).toBe(true)
    expect(payload.questions[0].note).toBe('Client will confirm before kickoff.')
    expect((await screen.findByRole('status')).textContent).toContain(
      'PDF download started.',
    )
  })

  it('generates only missing session artifacts before export', async () => {
    renderBriefPage(true, false, false)
    await screen.findByRole('textbox', { name: 'Brief title' })

    fireEvent.click(screen.getByRole('button', { name: 'Download project brief as DOCX' }))

    await waitFor(() => expect(mocks.exportProjectDocument).toHaveBeenCalledTimes(1))
    expect(mocks.requestDeliverables).toHaveBeenCalledTimes(1)
    expect(mocks.requestClarificationQuestions).toHaveBeenCalledTimes(1)
    const [, payload] = mocks.exportProjectDocument.mock.calls[0]
    expect(payload.deliverables).toEqual(generatedDeliverables)
    expect(payload.questions[0].resolved).toBe(false)
  })

  it('prevents duplicate export requests while a download is pending', async () => {
    let finishExport: (() => void) | undefined
    mocks.exportProjectDocument.mockImplementation(
      () =>
        new Promise<void>((resolve) => {
          finishExport = resolve
        }),
    )
    renderBriefPage()
    await screen.findByRole('textbox', { name: 'Brief title' })
    const pdfButton = screen.getByRole('button', { name: 'Download project brief as PDF' })

    fireEvent.click(pdfButton)
    fireEvent.click(pdfButton)

    await waitFor(() => expect(mocks.exportProjectDocument).toHaveBeenCalledTimes(1))
    expect(pdfButton).toHaveProperty('disabled', true)
    finishExport?.()
    await waitFor(() => expect(pdfButton).toHaveProperty('disabled', false))
  })

  it('shows a recoverable export error', async () => {
    mocks.exportProjectDocument.mockRejectedValue(new Error('The backend is unavailable.'))
    renderBriefPage()
    await screen.findByRole('textbox', { name: 'Brief title' })

    fireEvent.click(screen.getByRole('button', { name: 'Download project brief as DOCX' }))

    expect((await screen.findByRole('alert')).textContent).toContain(
      'The backend is unavailable.',
    )
  })
})
