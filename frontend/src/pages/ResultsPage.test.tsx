// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom'
import { BriefSessionProvider, useBriefSession } from '../contexts/BriefSessionContext'
import BriefPage from './BriefPage'
import DeliverablesPage from './DeliverablesPage'
import QuestionsPage from './QuestionsPage'
import ResultsPage from './ResultsPage'
import * as api from '../services/api'
import * as briefApi from '../services/briefApi'
import * as artifactsApi from '../services/analysisArtifactsApi'
import type { ProjectAnalysis, ProjectBrief } from '../types'

const sourceText =
  'Build a website for customer orders. The interface should look modern and respond fast.'

function makeAnalysis(): ProjectAnalysis {
  return {
    projectOverview: 'A customer ordering website.',
    confirmedRequirements: [
      {
        id: 'REQ-001',
        requirement: 'Build a website for customer orders.',
        evidence: 'Build a website for customer orders.',
        category: 'functional',
        status: 'confirmed',
        verification: {
          quoteFound: true,
          matchType: 'exact',
          interpretationSupported: true,
          matchedEvidence: 'Build a website for customer orders.',
          status: 'confirmed',
          reason: 'The source quotation is present.',
        },
      },
    ],
    unclearRequirements: [
      {
        id: 'UNC-001',
        requirement: 'The interface should look modern and respond fast.',
        evidence: 'The interface should look modern and respond fast.',
        reason: 'Clarify visual style and response-time targets.',
        status: 'unclear',
        verification: {
          quoteFound: true,
          matchType: 'exact',
          interpretationSupported: true,
          matchedEvidence: 'The interface should look modern and respond fast.',
          status: 'unclear',
          reason: 'Clarify visual style and response-time targets.',
        },
      },
    ],
    missingInformation: [
      {
        id: 'MIS-001',
        field: 'Order confirmation recipients',
        reason: 'The request does not state who receives order notifications.',
        status: 'missing',
        verification: {
          quoteFound: false,
          matchType: 'none',
          interpretationSupported: false,
          matchedEvidence: null,
          status: 'missing',
          reason: 'No specific value found.',
        },
      },
    ],
    unverifiedRequirements: [],
    contradictions: [],
    constraints: [],
    deadlines: [],
    responsibilities: [],
    potentialDeliverables: [],
    clarificationQuestions: [],
    requirementRelationships: [
      {
        id: 'REL-001',
        sourceId: 'REQ-001',
        targetId: 'MIS-001',
        type: 'blocked_by_unresolved',
        description: 'Order workflow depends on knowing confirmation recipients.',
        certainty: 'uncertain',
        evidence: null,
        status: 'uncertain',
        verification: {
          quoteFound: false,
          matchType: 'none',
          interpretationSupported: false,
          matchedEvidence: null,
          status: 'unverified',
          reason: 'Uncertain dependency on unresolved decision.',
        },
      },
    ],
  }
}

function makeInitialBrief(): ProjectBrief {
  return {
    title: 'To be confirmed',
    overview: 'Verified request scope: Build a website for customer orders.',
    objectives: [],
    confirmedRequirements: [
      {
        id: 'brief-REQ-001',
        sourceId: 'REQ-001',
        text: 'Build a website for customer orders.',
        status: 'confirmed',
        evidence: 'Build a website for customer orders.',
        note: 'The source quotation is present.',
      },
    ],
    functionalRequirements: [
      {
        id: 'brief-REQ-001',
        sourceId: 'REQ-001',
        text: 'Build a website for customer orders.',
        status: 'confirmed',
        evidence: 'Build a website for customer orders.',
        note: 'The source quotation is present.',
      },
    ],
    potentialDeliverables: [],
    constraints: [],
    deadlines: [],
    milestones: [],
    responsibilities: [],
    acceptanceCriteria: [],
    unclearRequirements: [
      {
        id: 'brief-UNC-001',
        sourceId: 'UNC-001',
        text: 'The interface should look modern and respond fast.',
        status: 'unclear',
        evidence: 'The interface should look modern and respond fast.',
        note: 'Clarify visual style and response-time targets.',
      },
    ],
    missingInformation: [
      {
        id: 'brief-MIS-001',
        sourceId: 'MIS-001',
        text: 'Order confirmation recipients',
        status: 'missing',
        evidence: null,
        note: 'To be confirmed. The request does not state who receives order notifications.',
      },
    ],
  }
}

function SessionSeed({ children }: { children: React.ReactNode }) {
  const { analysis, setAnalysis, setGeneratedBrief, setGeneratedDeliverables, setGeneratedClarificationQuestions } =
    useBriefSession()
  if (!analysis) {
    // Seed via synchronous effect-free helper button for explicit test initialization
    return (
      <div>
        <button
          type="button"
          onClick={() => {
            setAnalysis(sourceText, makeAnalysis())
            setGeneratedBrief(makeInitialBrief())
            setGeneratedDeliverables([
              {
                id: 'DEL-001',
                title: 'Build a website for customer orders.',
                description: '',
                sourceRequirementId: 'REQ-001',
                evidence: 'Build a website for customer orders.',
                status: 'completed',
                source: 'generated',
              },
            ])
            setGeneratedClarificationQuestions([
              {
                id: 'Q-001',
                question: 'What measurable timeframe should “The interface should look modern and respond fast.” meet?',
                priority: 'high',
                reason: 'Response-time targets are unclear.',
                relatedRequirementId: 'UNC-001',
                relatedField: null,
                sourceType: 'unclear_requirement',
                evidence: ['The interface should look modern and respond fast.'],
              },
            ])
          }}
        >
          Seed session
        </button>
        {children}
      </div>
    )
  }
  return <>{children}</>
}

function renderWorkspace(
  initialPath = '/results',
  initialState?: { analysis: ProjectAnalysis },
) {
  const initialEntry = initialState
    ? { pathname: initialPath, state: initialState }
    : initialPath
  return render(
    <BriefSessionProvider>
      <MemoryRouter initialEntries={[initialEntry]}>
        <nav>
          <Link to="/results">Results</Link>
          <Link to="/brief">Brief</Link>
          <Link to="/deliverables">Deliverables</Link>
          <Link to="/questions">Questions</Link>
        </nav>
        <SessionSeed>
          <Routes>
            <Route path="/results" element={<ResultsPage />} />
            <Route path="/brief" element={<BriefPage />} />
            <Route path="/deliverables" element={<DeliverablesPage />} />
            <Route path="/questions" element={<QuestionsPage />} />
          </Routes>
        </SessionSeed>
      </MemoryRouter>
    </BriefSessionProvider>,
  )
}

beforeEach(() => {
  vi.restoreAllMocks()
})

afterEach(cleanup)

describe('ResultsPage Phase 3 interactive traceability', () => {
  it('edits a confirmed requirement, preserves original evidence, and syncs brief & deliverables while keeping user edits', async () => {
    renderWorkspace('/results')
    fireEvent.click(screen.getByRole('button', { name: 'Seed session' }))

    // Add a user item on BriefPage and edit overview directly first
    fireEvent.click(screen.getByRole('link', { name: 'Brief' }))
    fireEvent.change(screen.getByLabelText('Project overview'), {
      target: { value: 'Custom user brief overview' },
    })
    fireEvent.click(screen.getByLabelText('Add objectives item'))

    // Return to Results and edit REQ-001 description & category
    fireEvent.click(screen.getByRole('link', { name: 'Results' }))
    fireEvent.click(screen.getByRole('button', { name: 'Edit requirement REQ-001' }))
    fireEvent.change(screen.getByLabelText('Edit description for REQ-001'), {
      target: { value: 'Build a secure customer ordering portal.' },
    })
    fireEvent.change(screen.getByLabelText('Edit category for REQ-001'), {
      target: { value: 'security' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }))

    // Traceability preserved on ResultsPage
    expect(screen.getByText('User edited')).toBeTruthy()
    expect(screen.getByText(/Original AI finding:/)).toBeTruthy()
    expect(screen.getAllByText('“Build a website for customer orders.”').length).toBeGreaterThan(0)

    // BriefPage synced REQ-001, removed from functionalRequirements (moved to security), preserved user overview & user-added item
    fireEvent.click(screen.getByRole('link', { name: 'Brief' }))
    expect(
      (screen.getByLabelText('Project overview') as HTMLTextAreaElement).value,
    ).toBe('Custom user brief overview')
    expect(
      (screen.getByLabelText('Confirmed requirements item 1') as HTMLTextAreaElement).value,
    ).toBe('Build a secure customer ordering portal.')
    expect(screen.queryByLabelText('Functional requirements item 1')).toBeNull()
    expect(screen.getByLabelText('Objectives item 1')).toBeTruthy()

    // DeliverablesPage synced title while preserving completed status
    fireEvent.click(screen.getByRole('link', { name: 'Deliverables' }))
    expect(screen.getByText('Build a secure customer ordering portal.')).toBeTruthy()
    const checkbox = screen.getByLabelText(
      'Mark Build a secure customer ordering portal. complete',
    ) as HTMLInputElement
    expect(checkbox.checked).toBe(true)

    // Reset requirement restores original AI wording and category
    fireEvent.click(screen.getByRole('link', { name: 'Results' }))
    fireEvent.click(screen.getByRole('button', { name: 'Reset requirement REQ-001' }))
    expect(screen.queryByText('User edited')).toBeNull()
  })

  it('rejects insufficient promotion and promotes unclear requirement only when supported, syncing questions & decisions', async () => {
    const resolveSpy = vi.spyOn(api, 'resolveRequirementOrDecision')
    resolveSpy
      .mockResolvedValueOnce({
        success: true,
        message: 'Evaluated.',
        data: {
          resolution: {
            id: 'UNC-001',
            targetType: 'unclear_requirement',
            originalText: 'The interface should look modern and respond fast.',
            currentText: 'The interface should look modern and respond fast.',
            originalClassification: 'unclear',
            currentClassification: 'unclear',
            verificationStatus: 'unresolved',
            promoted: false,
            resolved: false,
            userModified: true,
            originalCategory: null,
            currentCategory: 'performance',
            sourceQuote: 'The interface should look modern and respond fast.',
            clarificationAnswer: 'TBD',
            reason: 'A placeholder reply does not clarify the requirement.',
          },
        },
      })
      .mockResolvedValueOnce({
        success: true,
        message: 'Evaluated.',
        data: {
          resolution: {
            id: 'UNC-001',
            targetType: 'unclear_requirement',
            originalText: 'The interface should look modern and respond fast.',
            currentText: 'Respond under 2 seconds using high-contrast cream UI.',
            originalClassification: 'unclear',
            currentClassification: 'confirmed',
            verificationStatus: 'clarified_by_user',
            promoted: true,
            resolved: true,
            userModified: true,
            originalCategory: null,
            currentCategory: 'performance',
            sourceQuote: 'The interface should look modern and respond fast.',
            clarificationAnswer: 'Respond under 2 seconds with WCAG AA contrast.',
            reason: 'Clarification answer provides sufficient support.',
          },
        },
      })
      .mockResolvedValueOnce({
        success: true,
        message: 'Evaluated.',
        data: {
          resolution: {
            id: 'MIS-001',
            targetType: 'missing_information',
            originalText: 'Order confirmation recipients',
            currentText: 'Order confirmation recipients',
            originalClassification: 'missing',
            currentClassification: 'resolved',
            verificationStatus: 'clarified_by_user',
            promoted: false,
            resolved: true,
            userModified: true,
            originalCategory: null,
            currentCategory: null,
            sourceQuote: null,
            clarificationAnswer: 'Store managers receive confirmation emails.',
            reason: 'Missing decision recorded by user.',
          },
        },
      })

    renderWorkspace('/results')
    fireEvent.click(screen.getByRole('button', { name: 'Seed session' }))

    // Attempt insufficient promotion
    fireEvent.click(screen.getByRole('button', { name: 'Edit or resolve requirement UNC-001' }))
    fireEvent.change(screen.getByLabelText('Clarification answer for UNC-001'), {
      target: { value: 'TBD' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Verify & Promote' }))

    expect(
      await screen.findByText('A placeholder reply does not clarify the requirement.'),
    ).toBeTruthy()
    expect(screen.getByText('Unresolved')).toBeTruthy()

    // Supply concrete answer and promote
    fireEvent.change(screen.getByLabelText('Edit description for UNC-001'), {
      target: { value: 'Respond under 2 seconds using high-contrast cream UI.' },
    })
    fireEvent.change(screen.getByLabelText('Edit category for UNC-001'), {
      target: { value: 'performance' },
    })
    fireEvent.change(screen.getByLabelText('Clarification answer for UNC-001'), {
      target: { value: 'Respond under 2 seconds with WCAG AA contrast.' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Verify & Promote' }))

    expect(await screen.findByText('Clarified by user')).toBeTruthy()
    expect(screen.getByText(/Original classification: unclear · Current classification: confirmed/)).toBeTruthy()

    // Resolve missing decision MIS-001 and verify uncertain relationship preserved
    fireEvent.click(screen.getByRole('button', { name: 'Resolve decision MIS-001' }))
    fireEvent.change(screen.getByLabelText('Decision answer for MIS-001'), {
      target: { value: 'Store managers receive confirmation emails.' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Save decision' }))

    expect(await screen.findByText('Decision resolved')).toBeTruthy()
    expect(
      screen.getByText(/Decision answered; uncertain dependency relationship preserved\./),
    ).toBeTruthy()

    // QuestionsPage marks linked Q-001 resolved
    fireEvent.click(screen.getByRole('link', { name: 'Questions' }))
    expect(screen.getByText('1 / 1 resolved (100%)')).toBeTruthy()

    // DeliverablesPage includes promoted UNC-001 item
    fireEvent.click(screen.getByRole('link', { name: 'Deliverables' }))
    expect(
      screen.getByText('Respond under 2 seconds using high-contrast cream UI.'),
    ).toBeTruthy()
  })

  it('handles resolution API errors and supports resetting the session', async () => {
    vi.spyOn(api, 'resolveRequirementOrDecision').mockRejectedValue(
      new api.ApiRequestError('Could not evaluate resolution.', 500),
    )
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    vi.spyOn(briefApi, 'requestProjectBrief').mockResolvedValue({
      success: true,
      message: 'ok',
      data: { projectBrief: makeInitialBrief() },
    })
    vi.spyOn(artifactsApi, 'requestDeliverables').mockResolvedValue({
      success: true,
      message: 'ok',
      data: { deliverables: [] },
    })

    renderWorkspace('/results')
    fireEvent.click(screen.getByRole('button', { name: 'Seed session' }))

    fireEvent.click(screen.getByRole('button', { name: 'Edit or resolve requirement UNC-001' }))
    fireEvent.change(screen.getByLabelText('Clarification answer for UNC-001'), {
      target: { value: 'Respond under 2 seconds for checkout.' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Verify & Promote' }))

    expect(await screen.findByText('Could not evaluate resolution.')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Reset session' }))
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'No analysis available' })).toBeTruthy()
    })
  })

  it('clears stale location.state analysis when resetting session from ResultsPage', async () => {
    const seededAnalysis = makeAnalysis()
    renderWorkspace('/results', { analysis: seededAnalysis })
    fireEvent.click(screen.getByRole('button', { name: 'Seed session' }))

    expect(screen.getByText('Build a website for customer orders.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Reset session' }))

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'No analysis available' })).toBeTruthy()
    })
  })

  it('rejects confirmed requirement edits exceeding 2,000 characters without mutating session state', () => {
    renderWorkspace('/results')
    fireEvent.click(screen.getByRole('button', { name: 'Seed session' }))

    fireEvent.click(screen.getByRole('button', { name: 'Edit requirement REQ-001' }))
    fireEvent.change(screen.getByLabelText('Edit description for REQ-001'), {
      target: { value: 'a'.repeat(2001) },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }))

    expect(screen.getByRole('alert').textContent).toContain('2,000 characters')
    expect(screen.queryByText('User edited')).toBeNull()
    expect(screen.getByText('Build a website for customer orders.')).toBeTruthy()
  })

  it('keeps resolved clarification questions visible with answers when visiting /questions after resolving on /results', async () => {
    const baselineQuestions = [
      {
        id: 'Q-001',
        question: 'What measurable timeframe should “The interface should look modern and respond fast.” meet?',
        priority: 'high' as const,
        reason: 'Response-time targets are unclear.',
        relatedRequirementId: 'UNC-001',
        relatedField: null,
        sourceType: 'unclear_requirement' as const,
        evidence: ['The interface should look modern and respond fast.'],
      },
      {
        id: 'Q-002',
        question: 'What should the project specify for Order confirmation recipients?',
        priority: 'medium' as const,
        reason: 'The request does not state who receives order notifications.',
        relatedRequirementId: null,
        relatedField: 'Order confirmation recipients',
        sourceType: 'missing_information' as const,
        evidence: null,
      },
    ]
    const questionsSpy = vi
      .spyOn(artifactsApi, 'requestClarificationQuestions')
      .mockResolvedValue({
        success: true,
        message: 'ok',
        data: { questions: baselineQuestions },
      })
    vi.spyOn(api, 'resolveRequirementOrDecision')
      .mockResolvedValueOnce({
        success: true,
        message: 'Evaluated.',
        data: {
          resolution: {
            id: 'UNC-001',
            targetType: 'unclear_requirement',
            originalText: 'The interface should look modern and respond fast.',
            currentText: 'Respond under 2 seconds using high-contrast cream UI.',
            originalClassification: 'unclear',
            currentClassification: 'confirmed',
            verificationStatus: 'clarified_by_user',
            promoted: true,
            resolved: true,
            userModified: true,
            originalCategory: null,
            currentCategory: 'performance',
            sourceQuote: 'The interface should look modern and respond fast.',
            clarificationAnswer: 'Respond under 2 seconds with WCAG AA contrast.',
            reason: 'Clarification answer provides sufficient support.',
          },
        },
      })
      .mockResolvedValueOnce({
        success: true,
        message: 'Evaluated.',
        data: {
          resolution: {
            id: 'MIS-001',
            targetType: 'missing_information',
            originalText: 'Order confirmation recipients',
            currentText: 'Order confirmation recipients',
            originalClassification: 'missing',
            currentClassification: 'resolved',
            verificationStatus: 'clarified_by_user',
            promoted: false,
            resolved: true,
            userModified: true,
            originalCategory: null,
            currentCategory: null,
            sourceQuote: null,
            clarificationAnswer: 'Store managers receive confirmation emails.',
            reason: 'Missing decision recorded by user.',
          },
        },
      })

    function SeedWithoutQuestions({ children }: { children: React.ReactNode }) {
      const { analysis, setAnalysis } = useBriefSession()
      if (!analysis) {
        return (
          <button type="button" onClick={() => setAnalysis(sourceText, makeAnalysis())}>
            Seed without questions
          </button>
        )
      }
      return <>{children}</>
    }

    render(
      <BriefSessionProvider>
        <MemoryRouter initialEntries={['/results']}>
          <nav>
            <Link to="/results">Results</Link>
            <Link to="/questions">Questions</Link>
          </nav>
          <SeedWithoutQuestions>
            <Routes>
              <Route path="/results" element={<ResultsPage />} />
              <Route path="/questions" element={<QuestionsPage />} />
            </Routes>
          </SeedWithoutQuestions>
        </MemoryRouter>
      </BriefSessionProvider>,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Seed without questions' }))

    fireEvent.click(screen.getByRole('button', { name: 'Edit or resolve requirement UNC-001' }))
    fireEvent.change(screen.getByLabelText('Clarification answer for UNC-001'), {
      target: { value: 'Respond under 2 seconds with WCAG AA contrast.' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Verify & Promote' }))
    expect(await screen.findByText('Clarified by user')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Resolve decision MIS-001' }))
    fireEvent.change(screen.getByLabelText('Decision answer for MIS-001'), {
      target: { value: 'Store managers receive confirmation emails.' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Save decision' }))
    expect(await screen.findByText('Decision resolved')).toBeTruthy()

    fireEvent.click(screen.getByRole('link', { name: 'Questions' }))
    expect(await screen.findByText('2 / 2 resolved (100%)')).toBeTruthy()
    expect(questionsSpy).toHaveBeenCalledTimes(1)
    expect(
      (screen.getByRole('textbox', { name: 'Note for Q-001' }) as HTMLTextAreaElement).value,
    ).toBe('Respond under 2 seconds with WCAG AA contrast.')
    expect(
      (screen.getByRole('textbox', { name: 'Note for Q-002' }) as HTMLTextAreaElement).value,
    ).toBe('Store managers receive confirmation emails.')
    expect(screen.getAllByText('Resolved')).toHaveLength(2)
  })
})
