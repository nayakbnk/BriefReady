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
  AnalysisCategory,
  AnalysisResolutionsPayload,
  ClientClarificationQuestion,
  ClarificationQuestionState,
  DecisionResolutionOverlay,
  DeliverableChecklistItem,
  EvaluatedResolution,
  ProjectAnalysis,
  ProjectBrief,
  RequirementResolutionOverlay,
  TrackedDecision,
  TrackedRequirement,
} from '../types'
import {
  buildTrackedDecisions,
  buildTrackedRequirements,
  hasActiveResolutions,
  synchronizeBrief,
  synchronizeDeliverables,
} from '../utils/sessionSync'

type BriefSessionContextValue = {
  projectDescription: string | null
  analysis: ProjectAnalysis | null
  generatedBrief: ProjectBrief | null
  editedBrief: ProjectBrief | null
  generatedDeliverables: DeliverableChecklistItem[] | null
  editedDeliverables: DeliverableChecklistItem[] | null
  generatedClarificationQuestions: ClientClarificationQuestion[] | null
  clarificationQuestionStates: Record<string, ClarificationQuestionState>
  trackedRequirements: TrackedRequirement[]
  trackedDecisions: TrackedDecision[]
  activeResolutions: AnalysisResolutionsPayload | undefined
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
  applyConfirmedRequirementEdit: (
    requirementId: string,
    text: string,
    category: AnalysisCategory,
  ) => void
  applyRequirementResolution: (resolution: EvaluatedResolution) => void
  resetRequirement: (requirementId: string) => void
  applyDecisionResolution: (
    decisionId: string,
    answer: string,
    resolved: boolean,
  ) => void
  resetDecision: (decisionId: string) => void
  resetSession: () => void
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
  const [requirementOverrides, setRequirementOverrides] = useState<
    Record<string, RequirementResolutionOverlay>
  >({})
  const [requirementFeedback, setRequirementFeedback] = useState<Record<string, string>>({})
  const [decisionResolutions, setDecisionResolutions] = useState<
    Record<string, DecisionResolutionOverlay>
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
      setRequirementOverrides({})
      setRequirementFeedback({})
      setDecisionResolutions({})
      return true
    },
    [],
  )

  const resetSession = useCallback(() => {
    analysisRequestVersion.current += 1
    setProjectDescription(null)
    setAnalysisValue(null)
    setGeneratedBriefValue(null)
    setEditedBrief(null)
    setGeneratedDeliverablesValue(null)
    setEditedDeliverables(null)
    setGeneratedClarificationQuestionsValue(null)
    setClarificationQuestionStates({})
    setRequirementOverrides({})
    setRequirementFeedback({})
    setDecisionResolutions({})
  }, [])

  const trackedRequirements = useMemo(
    () =>
      analysis
        ? buildTrackedRequirements(analysis, requirementOverrides, requirementFeedback)
        : [],
    [analysis, requirementFeedback, requirementOverrides],
  )

  const trackedDecisions = useMemo(
    () => (analysis ? buildTrackedDecisions(analysis, decisionResolutions) : []),
    [analysis, decisionResolutions],
  )
  const trackedRequirementsRef = useRef(trackedRequirements)
  trackedRequirementsRef.current = trackedRequirements
  const trackedDecisionsRef = useRef(trackedDecisions)
  trackedDecisionsRef.current = trackedDecisions

  const activeResolutions = useMemo(() => {
    const payload: AnalysisResolutionsPayload = {
      requirements: requirementOverrides,
      decisions: decisionResolutions,
    }
    return hasActiveResolutions(payload) ? payload : undefined
  }, [decisionResolutions, requirementOverrides])

  const syncArtifacts = useCallback(
    (
      nextReqOverrides: Record<string, RequirementResolutionOverlay>,
      nextDecResolutions: Record<string, DecisionResolutionOverlay>,
      nextFeedback: Record<string, string>,
    ) => {
      if (!analysis) return
      const nextTrackedReqs = buildTrackedRequirements(
        analysis,
        nextReqOverrides,
        nextFeedback,
      )
      const nextTrackedDecs = buildTrackedDecisions(analysis, nextDecResolutions)

      if (generatedBrief && editedBrief) {
        const { nextGenerated, nextEdited } = synchronizeBrief(
          generatedBrief,
          editedBrief,
          nextTrackedReqs,
          nextTrackedDecs,
        )
        setGeneratedBriefValue(nextGenerated)
        setEditedBrief(nextEdited)
      }

      if (generatedDeliverables && editedDeliverables) {
        const { nextGenerated, nextEdited } = synchronizeDeliverables(
          generatedDeliverables,
          editedDeliverables,
          nextTrackedReqs,
        )
        setGeneratedDeliverablesValue(nextGenerated)
        setEditedDeliverables(nextEdited)
      }

      if (generatedClarificationQuestions) {
        const reqById = new Map(nextTrackedReqs.map((item) => [item.id, item]))
        const decByField = new Map(
          nextTrackedDecs.map((item) => [item.field.trim().toLowerCase(), item]),
        )
        setClarificationQuestionStates((current) => {
          const next = { ...current }
          for (const question of generatedClarificationQuestions) {
            if (question.relatedRequirementId) {
              const req = reqById.get(question.relatedRequirementId)
              if (req && req.originalClassification === 'unclear') {
                const existing = next[question.id] ?? { resolved: false, note: '' }
                if (req.verificationStatus === 'clarified_by_user') {
                  next[question.id] = {
                    resolved: true,
                    note: existing.note.trim()
                      ? existing.note
                      : (req.clarificationAnswer ?? ''),
                  }
                } else {
                  next[question.id] = {
                    resolved: false,
                    note: existing.note,
                  }
                }
              }
            }
            if (question.relatedField && question.sourceType === 'missing_information') {
              const dec = decByField.get(question.relatedField.trim().toLowerCase())
              if (dec) {
                const existing = next[question.id] ?? { resolved: false, note: '' }
                if (dec.status === 'resolved') {
                  next[question.id] = {
                    resolved: true,
                    note: existing.note.trim() ? existing.note : dec.answer,
                  }
                } else {
                  next[question.id] = {
                    resolved: false,
                    note: existing.note,
                  }
                }
              }
            }
          }
          return next
        })
      }
    },
    [
      analysis,
      editedBrief,
      editedDeliverables,
      generatedBrief,
      generatedClarificationQuestions,
      generatedDeliverables,
    ],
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
      const copied = items.map((item) => ({
        ...item,
        evidence: item.evidence ? [...item.evidence] : null,
      }))
      setGeneratedClarificationQuestionsValue(copied)
      const initialStates: Record<string, ClarificationQuestionState> = {}
      const reqById = new Map(trackedRequirementsRef.current.map((req) => [req.id, req]))
      const decByField = new Map(
        trackedDecisionsRef.current.map((dec) => [dec.field.trim().toLowerCase(), dec]),
      )
      for (const question of copied) {
        if (question.relatedRequirementId) {
          const req = reqById.get(question.relatedRequirementId)
          if (req?.verificationStatus === 'clarified_by_user') {
            initialStates[question.id] = {
              resolved: true,
              note: req.clarificationAnswer ?? '',
            }
          }
        }
        if (question.relatedField && question.sourceType === 'missing_information') {
          const dec = decByField.get(question.relatedField.trim().toLowerCase())
          if (dec?.status === 'resolved') {
            initialStates[question.id] = {
              resolved: true,
              note: dec.answer,
            }
          }
        }
      }
      setClarificationQuestionStates(initialStates)
    },
    [],
  )

  const applyConfirmedRequirementEdit = useCallback(
    (requirementId: string, text: string, category: AnalysisCategory) => {
      if (!analysis) return
      const original = analysis.confirmedRequirements.find(
        (item) => item.id === requirementId,
      )
      if (!original) return
      const trimmed = text.trim()
      if (!trimmed) return

      const nextOverrides = { ...requirementOverrides }
      if (trimmed === original.requirement && category === original.category) {
        delete nextOverrides[requirementId]
      } else {
        nextOverrides[requirementId] = {
          text: trimmed,
          category,
        }
      }
      const nextFeedback = { ...requirementFeedback }
      delete nextFeedback[requirementId]
      setRequirementOverrides(nextOverrides)
      setRequirementFeedback(nextFeedback)
      syncArtifacts(nextOverrides, decisionResolutions, nextFeedback)
    },
    [analysis, decisionResolutions, requirementFeedback, requirementOverrides, syncArtifacts],
  )

  const applyRequirementResolution = useCallback(
    (resolution: EvaluatedResolution) => {
      const nextOverrides = { ...requirementOverrides }
      nextOverrides[resolution.id] = {
        text: resolution.currentText,
        category: resolution.currentCategory ?? 'other',
        ...(resolution.clarificationAnswer
          ? { clarificationAnswer: resolution.clarificationAnswer }
          : {}),
        promote: resolution.promoted,
      }
      const nextFeedback = {
        ...requirementFeedback,
        [resolution.id]: resolution.reason,
      }
      setRequirementOverrides(nextOverrides)
      setRequirementFeedback(nextFeedback)
      syncArtifacts(nextOverrides, decisionResolutions, nextFeedback)
    },
    [decisionResolutions, requirementFeedback, requirementOverrides, syncArtifacts],
  )

  const resetRequirement = useCallback(
    (requirementId: string) => {
      const nextOverrides = { ...requirementOverrides }
      delete nextOverrides[requirementId]
      const nextFeedback = { ...requirementFeedback }
      delete nextFeedback[requirementId]
      setRequirementOverrides(nextOverrides)
      setRequirementFeedback(nextFeedback)
      syncArtifacts(nextOverrides, decisionResolutions, nextFeedback)
    },
    [decisionResolutions, requirementFeedback, requirementOverrides, syncArtifacts],
  )

  const applyDecisionResolution = useCallback(
    (decisionId: string, answer: string, resolved: boolean) => {
      if (!resolved) return
      const nextDecisions = {
        ...decisionResolutions,
        [decisionId]: { answer: answer.trim() },
      }
      setDecisionResolutions(nextDecisions)
      syncArtifacts(requirementOverrides, nextDecisions, requirementFeedback)
    },
    [decisionResolutions, requirementFeedback, requirementOverrides, syncArtifacts],
  )

  const resetDecision = useCallback(
    (decisionId: string) => {
      const nextDecisions = { ...decisionResolutions }
      delete nextDecisions[decisionId]
      setDecisionResolutions(nextDecisions)
      syncArtifacts(requirementOverrides, nextDecisions, requirementFeedback)
    },
    [decisionResolutions, requirementFeedback, requirementOverrides, syncArtifacts],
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
      const requirementEditsChanged =
        Object.keys(requirementOverrides).length > 0 ||
        Object.keys(decisionResolutions).length > 0
      return (
        briefChanged ||
        deliverablesChanged ||
        questionsChanged ||
        requirementEditsChanged
      )
    },
    [
      clarificationQuestionStates,
      decisionResolutions,
      editedBrief,
      editedDeliverables,
      generatedBrief,
      generatedDeliverables,
      requirementOverrides,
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
      trackedRequirements,
      trackedDecisions,
      activeResolutions,
      hasUnsavedEdits,
      beginAnalysisRequest,
      setAnalysis,
      setGeneratedBrief,
      setEditedBrief,
      setGeneratedDeliverables,
      setEditedDeliverables,
      setGeneratedClarificationQuestions,
      updateClarificationQuestionState,
      applyConfirmedRequirementEdit,
      applyRequirementResolution,
      resetRequirement,
      applyDecisionResolution,
      resetDecision,
      resetSession,
    }),
    [
      activeResolutions,
      analysis,
      applyConfirmedRequirementEdit,
      applyDecisionResolution,
      applyRequirementResolution,
      beginAnalysisRequest,
      clarificationQuestionStates,
      editedBrief,
      editedDeliverables,
      generatedClarificationQuestions,
      generatedBrief,
      generatedDeliverables,
      hasUnsavedEdits,
      projectDescription,
      resetDecision,
      resetRequirement,
      resetSession,
      setAnalysis,
      setEditedDeliverables,
      setGeneratedClarificationQuestions,
      setGeneratedDeliverables,
      setGeneratedBrief,
      setEditedBrief,
      trackedDecisions,
      trackedRequirements,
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
