// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { useEffect, type ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { BriefSessionProvider, useBriefSession } from '../contexts/BriefSessionContext'
import type {
  GeneratedClarificationQuestionsResponse,
  ProjectAnalysis,
} from '../types'
import QuestionsPage from './QuestionsPage'

const mocks = vi.hoisted(() => ({
  requestClarificationQuestions: vi.fn(),
}))

vi.mock('../services/analysisArtifactsApi', () => ({
  requestClarificationQuestions: mocks.requestClarificationQuestions,
}))

const source = 'Build a website for our business.'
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

const questions: GeneratedClarificationQuestionsResponse['data']['questions'] = [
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
  {
    id: 'Q-002',
    question: 'What specific visual criteria should “modern” meet?',
    priority: 'low',
    reason: 'The requested style is not defined by measurable criteria.',
    relatedRequirementId: 'UNC-001',
    relatedField: null,
    sourceType: 'unclear_requirement',
    evidence: ['The website should look modern.'],
  },
]

function SeedSession({ children }: { children: ReactNode }) {
  const { setAnalysis } = useBriefSession()
  useEffect(() => {
    setAnalysis(source, analysis)
  }, [setAnalysis])
  return children
}

function QuestionStateProbe() {
  const { clarificationQuestionStates } = useBriefSession()
  return (
    <output data-testid="question-states">
      {JSON.stringify(clarificationQuestionStates)}
    </output>
  )
}

function renderQuestionsPage(withAnalysis = true) {
  return render(
    <BriefSessionProvider>
      <MemoryRouter initialEntries={['/questions']}>
        {withAnalysis ? (
          <SeedSession>
            <Routes>
              <Route
                path="/questions"
                element={
                  <>
                    <QuestionsPage />
                    <QuestionStateProbe />
                  </>
                }
              />
            </Routes>
          </SeedSession>
        ) : (
          <Routes>
            <Route path="/questions" element={<QuestionsPage />} />
          </Routes>
        )}
      </MemoryRouter>
    </BriefSessionProvider>,
  )
}

beforeEach(() => {
  vi.resetAllMocks()
  const response: GeneratedClarificationQuestionsResponse = {
    success: true,
    message: 'Clarification questions generated successfully.',
    data: { questions },
  }
  mocks.requestClarificationQuestions.mockResolvedValue(response)
})

afterEach(cleanup)

describe('QuestionsPage', () => {
  it('shows an empty state and does not request questions without analysis', () => {
    renderQuestionsPage(false)

    expect(screen.getByRole('heading', { name: 'No analysis available' })).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Analyse a request' })).toBeTruthy()
    expect(mocks.requestClarificationQuestions).not.toHaveBeenCalled()
  })

  it('filters by priority and keeps resolution and notes in session state', async () => {
    renderQuestionsPage()

    expect(await screen.findByText(questions[0].question)).toBeTruthy()
    expect(screen.getByText(questions[1].question)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'high (1)' }))

    expect(screen.getByText(questions[0].question)).toBeTruthy()
    expect(screen.queryByText(questions[1].question)).toBeNull()

    fireEvent.click(screen.getByLabelText('Mark resolved'))
    fireEvent.change(screen.getByRole('textbox', { name: 'Note for Q-001' }), {
      target: { value: 'Discuss with the client.' },
    })

    await waitFor(() =>
      expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('50'),
    )
    expect(JSON.parse(screen.getByTestId('question-states').textContent ?? '{}')).toEqual({
      'Q-001': { resolved: true, note: 'Discuss with the client.' },
    })
    expect(screen.getByText('Resolved')).toBeTruthy()

    fireEvent.click(screen.getByLabelText('Mark resolved'))
    await waitFor(() =>
      expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('0'),
    )
    expect(JSON.parse(screen.getByTestId('question-states').textContent ?? '{}')).toEqual({
      'Q-001': { resolved: false, note: 'Discuss with the client.' },
    })
  })

  it('copies an individual question and all questions', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText },
    })
    renderQuestionsPage()
    await screen.findByText(questions[0].question)

    fireEvent.click(screen.getByRole('button', { name: 'Copy question Q-001' }))
    await waitFor(() => expect(writeText).toHaveBeenLastCalledWith(questions[0].question))

    fireEvent.click(screen.getByRole('button', { name: 'Copy all questions' }))
    await waitFor(() => expect(writeText).toHaveBeenCalledTimes(2))
    expect(writeText.mock.calls[1][0]).toContain('[HIGH] What budget has been allocated')
    expect(writeText.mock.calls[1][0]).toContain('[LOW] What specific visual criteria')
  })

  it('shows an informative empty state when no questions are generated', async () => {
    const response: GeneratedClarificationQuestionsResponse = {
      success: true,
      message: 'Clarification questions generated successfully.',
      data: { questions: [] },
    }
    mocks.requestClarificationQuestions.mockResolvedValue(response)
    renderQuestionsPage()

    expect(
      await screen.findByRole('heading', { name: 'No clarification questions needed' }),
    ).toBeTruthy()
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('0')
  })
})
