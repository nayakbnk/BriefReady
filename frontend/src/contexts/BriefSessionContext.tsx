import {
  createContext,
  useContext,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react'
import type {
  ClientClarificationQuestion,
  ClarificationQuestionState,
  DeliverableChecklistItem,
  ProjectAnalysis,
  ProjectBrief,
} from '../types'

type BriefSessionContextValue = {
  projectDescription: string | null
  analysis: ProjectAnalysis | null
  generatedBrief: ProjectBrief | null
  editedBrief: ProjectBrief | null
  generatedDeliverables: DeliverableChecklistItem[] | null
  editedDeliverables: DeliverableChecklistItem[] | null
  generatedClarificationQuestions: ClientClarificationQuestion[] | null
  clarificationQuestionStates: Record<string, ClarificationQuestionState>
  hasUnsavedEdits: boolean
  beginAnalysisRequest: () => number
  setAnalysis: (
    description: string,
    analysis: ProjectAnalysis,
    requestId?: number,
  ) => boolean
  setGeneratedBrief: (brief: ProjectBrief) => void
  setEditedBrief: (brief: ProjectBrief) => void
  setGeneratedDeliverables: (items: DeliverableChecklistItem[]) => void
  setEditedDeliverables: (items: DeliverableChecklistItem[]) => void
  setGeneratedClarificationQuestions: (items: ClientClarificationQuestion[]) => void
  updateClarificationQuestionState: (
    questionId: string,
    update: Partial<ClarificationQuestionState>,
  ) => void
}

function copyBrief(brief: ProjectBrief): ProjectBrief {
  return {
    ...brief,
    objectives: brief.objectives.map((item) => ({ ...item })),
    confirmedRequirements: brief.confirmedRequirements.map((item) => ({ ...item })),
    functionalRequirements: brief.functionalRequirements.map((item) => ({ ...item })),
    potentialDeliverables: brief.potentialDeliverables.map((item) => ({ ...item })),
    constraints: brief.constraints.map((item) => ({ ...item })),
    deadlines: brief.deadlines.map((item) => ({ ...item })),
    milestones: brief.milestones.map((item) => ({ ...item })),
    responsibilities: brief.responsibilities.map((item) => ({ ...item })),
    acceptanceCriteria: brief.acceptanceCriteria.map((item) => ({ ...item })),
    unclearRequirements: brief.unclearRequirements.map((item) => ({ ...item })),
    missingInformation: brief.missingInformation.map((item) => ({ ...item })),
  }
}

const BriefSessionContext = createContext<BriefSessionContextValue | null>(null)

export function BriefSessionProvider({ children }: { children: ReactNode }) {
  const [projectDescription, setProjectDescription] = useState<string | null>(null)
  const [analysis, setAnalysisValue] = useState<ProjectAnalysis | null>(null)
  const [generatedBrief, setGeneratedBriefValue] = useState<ProjectBrief | null>(null)
  const [editedBrief, setEditedBrief] = useState<ProjectBrief | null>(null)
  const [generatedDeliverables, setGeneratedDeliverablesValue] = useState<
    DeliverableChecklistItem[] | null
  >(null)
  const [editedDeliverables, setEditedDeliverables] = useState<
    DeliverableChecklistItem[] | null
  >(null)
  const [generatedClarificationQuestions, setGeneratedClarificationQuestionsValue] =
    useState<ClientClarificationQuestion[] | null>(null)
  const [clarificationQuestionStates, setClarificationQuestionStates] = useState<
    Record<string, ClarificationQuestionState>
  >({})
  const analysisRequestVersion = useRef(0)

  const beginAnalysisRequest = useCallback(() => {
    analysisRequestVersion.current += 1
    return analysisRequestVersion.current
  }, [])

  const setAnalysis = useCallback(
    (description: string, nextAnalysis: ProjectAnalysis, requestId?: number) => {
      if (requestId !== undefined && requestId !== analysisRequestVersion.current) {
        return false
      }

      analysisRequestVersion.current += 1
      setProjectDescription(description)
      setAnalysisValue(nextAnalysis)
      setGeneratedBriefValue(null)
      setEditedBrief(null)
      setGeneratedDeliverablesValue(null)
      setEditedDeliverables(null)
      setGeneratedClarificationQuestionsValue(null)
      setClarificationQuestionStates({})
      return true
    },
    [],
  )

  const setGeneratedBrief = useCallback((brief: ProjectBrief) => {
    setGeneratedBriefValue(brief)
    setEditedBrief(copyBrief(brief))
  }, [])

  const setGeneratedDeliverables = useCallback((items: DeliverableChecklistItem[]) => {
    const original = items.map((item) => ({ ...item }))
    setGeneratedDeliverablesValue(original)
    setEditedDeliverables(original.map((item) => ({ ...item })))
  }, [])

  const setGeneratedClarificationQuestions = useCallback(
    (items: ClientClarificationQuestion[]) => {
      setGeneratedClarificationQuestionsValue(items.map((item) => ({
        ...item,
        evidence: item.evidence ? [...item.evidence] : null,
      })))
      setClarificationQuestionStates({})
    },
    [],
  )

  const updateClarificationQuestionState = useCallback(
    (questionId: string, update: Partial<ClarificationQuestionState>) => {
      setClarificationQuestionStates((current) => {
        const existing = current[questionId] ?? { resolved: false, note: '' }
        return {
          ...current,
          [questionId]: {
            resolved: update.resolved ?? existing.resolved,
            note: update.note ?? existing.note,
          },
        }
      })
    },
    [],
  )

  const hasUnsavedEdits = useMemo(
    () => {
      const briefChanged =
        generatedBrief !== null &&
        editedBrief !== null &&
        JSON.stringify(generatedBrief) !== JSON.stringify(editedBrief)
      const deliverablesChanged =
        generatedDeliverables !== null &&
        editedDeliverables !== null &&
        JSON.stringify(generatedDeliverables) !== JSON.stringify(editedDeliverables)
      const questionsChanged = Object.values(clarificationQuestionStates).some(
        (state) => state.resolved || state.note.trim().length > 0,
      )
      return briefChanged || deliverablesChanged || questionsChanged
    },
    [
      clarificationQuestionStates,
      editedBrief,
      editedDeliverables,
      generatedBrief,
      generatedDeliverables,
    ],
  )

  useEffect(() => {
    if (!hasUnsavedEdits) {
      return
    }

    const warnBeforeLeaving = (event: BeforeUnloadEvent) => {
      event.preventDefault()
      event.returnValue = ''
    }

    window.addEventListener('beforeunload', warnBeforeLeaving)
    return () => window.removeEventListener('beforeunload', warnBeforeLeaving)
  }, [hasUnsavedEdits])

  const value = useMemo(
    () => ({
      projectDescription,
      analysis,
      generatedBrief,
      editedBrief,
      generatedDeliverables,
      editedDeliverables,
      generatedClarificationQuestions,
      clarificationQuestionStates,
      hasUnsavedEdits,
      beginAnalysisRequest,
      setAnalysis,
      setGeneratedBrief,
      setEditedBrief,
      setGeneratedDeliverables,
      setEditedDeliverables,
      setGeneratedClarificationQuestions,
      updateClarificationQuestionState,
    }),
    [
      analysis,
      beginAnalysisRequest,
      clarificationQuestionStates,
      editedBrief,
      editedDeliverables,
      generatedClarificationQuestions,
      generatedBrief,
      generatedDeliverables,
      hasUnsavedEdits,
      projectDescription,
      setAnalysis,
      setEditedDeliverables,
      setGeneratedClarificationQuestions,
      setGeneratedDeliverables,
      setGeneratedBrief,
      setEditedBrief,
      updateClarificationQuestionState,
    ],
  )

  return <BriefSessionContext.Provider value={value}>{children}</BriefSessionContext.Provider>
}

export function useBriefSession(): BriefSessionContextValue {
  const context = useContext(BriefSessionContext)
  if (!context) {
    throw new Error('useBriefSession must be used within BriefSessionProvider.')
  }
  return context
}
