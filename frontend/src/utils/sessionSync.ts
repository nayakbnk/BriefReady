import type {
  AnalysisResolutionsPayload,
  BriefItem,
  ClarificationQuestionState,
  ClientClarificationQuestion,
  DeliverableChecklistItem,
  ProjectAnalysis,
  ProjectBrief,
  TrackedDecision,
  TrackedRequirement,
} from '../types'

export function hasActiveResolutions(
  resolutions: AnalysisResolutionsPayload | undefined,
): resolutions is AnalysisResolutionsPayload {
  if (!resolutions) return false
  return (
    Object.keys(resolutions.requirements).length > 0 ||
    Object.keys(resolutions.decisions).length > 0
  )
}

export function buildTrackedRequirements(
  analysis: ProjectAnalysis,
  overrides: Record<
    string,
    {
      text?: string
      category?: TrackedRequirement['currentCategory']
      clarificationAnswer?: string
      promote?: boolean
    }
  >,
  feedback: Record<string, string>,
): TrackedRequirement[] {
  const confirmed: TrackedRequirement[] = analysis.confirmedRequirements.map((item) => {
    const override = overrides[item.id]
    const currentText = override?.text ?? item.requirement
    const currentCategory = override?.category ?? item.category
    const userModified =
      currentText !== item.requirement || currentCategory !== item.category
    return {
      id: item.id,
      originalText: item.requirement,
      currentText,
      originalClassification: 'confirmed',
      currentClassification: 'confirmed',
      verificationStatus: 'source_verified',
      userModified,
      originalCategory: item.category,
      currentCategory,
      sourceQuote: item.verification.matchedEvidence ?? null,
      modelEvidence: item.evidence,
      reason: item.verification.reason,
      clarificationAnswer: null,
      resolutionFeedback: feedback[item.id] ?? null,
    }
  })

  const unclear: TrackedRequirement[] = analysis.unclearRequirements.map((item) => {
    const override = overrides[item.id]
    const currentText = override?.text ?? item.requirement
    const currentCategory = override?.category ?? 'other'
    const clarificationAnswer = override?.clarificationAnswer ?? null
    const promoted = Boolean(override?.promote && clarificationAnswer)
    const userModified =
      currentText !== item.requirement ||
      Boolean(clarificationAnswer) ||
      override?.category !== undefined
    return {
      id: item.id,
      originalText: item.requirement,
      currentText,
      originalClassification: 'unclear',
      currentClassification: promoted ? 'confirmed' : 'unclear',
      verificationStatus: promoted ? 'clarified_by_user' : 'unresolved',
      userModified,
      originalCategory: null,
      currentCategory,
      sourceQuote: item.verification.matchedEvidence ?? null,
      modelEvidence: item.evidence,
      reason: item.reason,
      clarificationAnswer,
      resolutionFeedback: feedback[item.id] ?? null,
    }
  })

  return [...confirmed, ...unclear]
}

export function buildTrackedDecisions(
  analysis: ProjectAnalysis,
  decisions: Record<string, { answer: string }>,
): TrackedDecision[] {
  const relationships = analysis.requirementRelationships ?? []
  return analysis.missingInformation.map((item) => {
    const recorded = decisions[item.id]?.answer?.trim() ?? ''
    const dependentRequirementIds = relationships
      .filter((rel) => rel.targetId === item.id && rel.type === 'blocked_by_unresolved')
      .map((rel) => rel.sourceId)
    return {
      id: item.id,
      field: item.field,
      reason: item.reason,
      status: recorded ? 'resolved' : 'unresolved',
      answer: recorded,
      dependentRequirementIds,
    }
  })
}

function briefItemFromRequirement(req: TrackedRequirement): BriefItem {
  const note =
    req.verificationStatus === 'clarified_by_user' && req.clarificationAnswer
      ? `Clarified by user decision: ${req.clarificationAnswer} (original source quotation preserved).`
      : req.userModified
        ? 'User-edited requirement; original source quotation preserved.'
        : req.reason

  return {
    id: `brief-${req.id}`,
    sourceId: req.id,
    text: req.currentText,
    status: req.currentClassification,
    evidence: req.sourceQuote,
    note,
  }
}

function mergeBriefSection(
  nextGenerated: BriefItem[],
  prevGenerated: BriefItem[],
  currentEdited: BriefItem[],
): BriefItem[] {
  const prevById = new Map(prevGenerated.map((item) => [item.id, item]))
  const editedById = new Map(currentEdited.map((item) => [item.id, item]))
  const userAdded = currentEdited.filter((item) => item.id.startsWith('user-'))

  const mergedGenerated = nextGenerated.map((nextItem) => {
    const prevItem = prevById.get(nextItem.id)
    const editedItem = editedById.get(nextItem.id)
    const editedDirectlyOnBrief =
      editedItem !== undefined &&
      prevItem !== undefined &&
      editedItem.text !== prevItem.text
    if (editedDirectlyOnBrief) {
      return {
        ...nextItem,
        text: editedItem.text,
      }
    }
    return nextItem
  })

  return [...mergedGenerated, ...userAdded.map((item) => ({ ...item }))]
}

export function synchronizeBrief(
  prevGenerated: ProjectBrief,
  currentEdited: ProjectBrief,
  trackedRequirements: TrackedRequirement[],
  trackedDecisions: TrackedDecision[],
): { nextGenerated: ProjectBrief; nextEdited: ProjectBrief } {
  const confirmedItems = trackedRequirements
    .filter((req) => req.currentClassification === 'confirmed')
    .map(briefItemFromRequirement)
  const functionalItems = trackedRequirements
    .filter(
      (req) =>
        req.currentClassification === 'confirmed' && req.currentCategory === 'functional',
    )
    .map(briefItemFromRequirement)
  const unclearItems = trackedRequirements
    .filter((req) => req.currentClassification === 'unclear')
    .map(briefItemFromRequirement)
  const missingItems: BriefItem[] = trackedDecisions.map((decision) => ({
    id: `brief-${decision.id}`,
    sourceId: decision.id,
    text: decision.field,
    status: 'missing',
    evidence: null,
    note:
      decision.status === 'resolved'
        ? `Resolved by user decision: ${decision.answer}`
        : `To be confirmed. ${decision.reason}`,
  }))

  const nextOverview = confirmedItems.length
    ? `Verified request scope: ${confirmedItems.map((item) => item.text).join('; ')}`
    : 'To be confirmed'

  const nextGenerated: ProjectBrief = {
    ...prevGenerated,
    overview: nextOverview,
    confirmedRequirements: confirmedItems,
    functionalRequirements: functionalItems,
    unclearRequirements: unclearItems,
    missingInformation: missingItems,
  }

  const nextEdited: ProjectBrief = {
    ...currentEdited,
    overview:
      currentEdited.overview === prevGenerated.overview
        ? nextOverview
        : currentEdited.overview,
    confirmedRequirements: mergeBriefSection(
      confirmedItems,
      prevGenerated.confirmedRequirements,
      currentEdited.confirmedRequirements,
    ),
    functionalRequirements: mergeBriefSection(
      functionalItems,
      prevGenerated.functionalRequirements,
      currentEdited.functionalRequirements,
    ),
    unclearRequirements: mergeBriefSection(
      unclearItems,
      prevGenerated.unclearRequirements,
      currentEdited.unclearRequirements,
    ),
    missingInformation: mergeBriefSection(
      missingItems,
      prevGenerated.missingInformation,
      currentEdited.missingInformation,
    ),
  }

  return { nextGenerated, nextEdited }
}

export function synchronizeDeliverables(
  prevGenerated: DeliverableChecklistItem[],
  currentEdited: DeliverableChecklistItem[],
  trackedRequirements: TrackedRequirement[],
): { nextGenerated: DeliverableChecklistItem[]; nextEdited: DeliverableChecklistItem[] } {
  const nextGenerated: DeliverableChecklistItem[] = trackedRequirements
    .filter((req) => req.currentClassification === 'confirmed' && req.sourceQuote)
    .map((req) => {
      const [prefix, numberPart] = req.id.split('-', 2)
      const id = prefix === 'REQ' ? `DEL-${numberPart}` : `DEL-${prefix}-${numberPart}`
      return {
        id,
        title: req.currentText,
        description:
          req.verificationStatus === 'clarified_by_user' && req.clarificationAnswer
            ? `Clarified by user: ${req.clarificationAnswer}`
            : '',
        sourceRequirementId: req.id,
        evidence: req.sourceQuote,
        status: 'pending',
        source: 'generated',
      }
    })

  const editedById = new Map(currentEdited.map((item) => [item.id, item]))
  const prevById = new Map(prevGenerated.map((item) => [item.id, item]))
  const userAdded = currentEdited.filter((item) => item.source === 'user')

  const mergedGenerated = nextGenerated.map((nextItem) => {
    const existingEdited = editedById.get(nextItem.id)
    const existingPrev = prevById.get(nextItem.id)
    if (!existingEdited) return nextItem
    return {
      ...nextItem,
      status: existingEdited.status,
      description:
        existingPrev && existingEdited.description !== existingPrev.description
          ? existingEdited.description
          : nextItem.description,
    }
  })

  return {
    nextGenerated,
    nextEdited: [...mergedGenerated, ...userAdded.map((item) => ({ ...item }))],
  }
}

export function resolveInitialQuestionStates(
  questions: ClientClarificationQuestion[],
  trackedRequirements: TrackedRequirement[],
  trackedDecisions: TrackedDecision[],
): Record<string, ClarificationQuestionState> {
  const states: Record<string, ClarificationQuestionState> = {}
  const reqById = new Map(trackedRequirements.map((req) => [req.id, req]))
  const decByField = new Map(
    trackedDecisions.map((dec) => [dec.field.trim().toLowerCase(), dec]),
  )

  for (const question of questions) {
    if (question.relatedRequirementId) {
      const req = reqById.get(question.relatedRequirementId)
      if (req?.verificationStatus === 'clarified_by_user') {
        states[question.id] = {
          resolved: true,
          note: req.clarificationAnswer ?? '',
        }
      }
    }
    if (question.relatedField && question.sourceType === 'missing_information') {
      const dec = decByField.get(question.relatedField.trim().toLowerCase())
      if (dec?.status === 'resolved') {
        states[question.id] = {
          resolved: true,
          note: dec.answer,
        }
      }
    }
  }
  return states
}
