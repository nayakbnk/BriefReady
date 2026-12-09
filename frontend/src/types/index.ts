export type RequirementCategory = 'confirmed' | 'unclear' | 'missing'

export type Requirement = {
  id: string
  category: RequirementCategory
  title: string
  detail: string
  evidence?: string
  evidenceLabel?: string
  modelEvidence?: string
}

export type QuestionPriority = 'high' | 'medium' | 'low'
export type RequirementStatus = 'confirmed' | 'unclear' | 'missing' | 'unverified'
export type EvidenceMatchType = 'exact' | 'normalized' | 'none'

export type AnalysisCategory =
  | 'functional'
  | 'non-functional'
  | 'content'
  | 'design'
  | 'integration'
  | 'security'
  | 'performance'
  | 'other'

export type ConfirmedRequirement = {
  id: string
  requirement: string
  evidence: string
  category: AnalysisCategory
  status: 'confirmed'
  verification: EvidenceVerification
}

export type UnclearRequirement = {
  id: string
  requirement: string
  evidence: string
  reason: string
  status: 'unclear'
  verification: EvidenceVerification
}

export interface EvidenceVerification {
  quoteFound: boolean
  matchType: EvidenceMatchType
  interpretationSupported: boolean
  matchedEvidence: string | null
  status: RequirementStatus
  reason: string
}

export interface EvidenceMatchVerification {
  quoteFound: true
  matchType: 'exact' | 'normalized'
  matchedEvidence: string
}

export interface ContradictionVerification {
  status: 'confirmed'
  interpretationSupported: true
  evidenceMatches: EvidenceMatchVerification[]
  reason: string
}

export type MissingInformation = {
  id: string
  field: string
  reason: string
  status: 'missing'
  verification: EvidenceVerification
}

export type UnverifiedSourceType =
  | 'requirement'
  | 'constraint'
  | 'deadline'
  | 'responsibility'
  | 'deliverable'
  | 'missingInformation'
  | 'contradiction'

export type UnverifiedRequirement = {
  id: string
  sourceType: UnverifiedSourceType
  requirement: string
  evidence: string | null
  evidenceQuotes: string[] | null
  category: AnalysisCategory | null
  reason: string
  status: 'unverified'
  verification: EvidenceVerification
}

export type Contradiction = {
  id: string
  description: string
  evidence: string[]
  reason: string
  verification: ContradictionVerification
}

export type AnalysisConstraint = {
  id: string
  constraint: string
  evidence: string
  status: 'confirmed' | 'unclear'
  verification: EvidenceVerification
}

export type AnalysisDeadline = {
  id: string
  deadline: string
  evidence: string
  status: 'confirmed' | 'unclear'
  verification: EvidenceVerification
}

export type AnalysisResponsibility = {
  id: string
  responsibility: string
  evidence: string
  status: 'confirmed' | 'unclear'
  verification: EvidenceVerification
}

export type PotentialDeliverable = {
  id: string
  deliverable: string
  evidence: string
  status: 'confirmed' | 'unclear'
  verification: EvidenceVerification
}

export type ClarificationQuestion = {
  id: string
  question: string
  relatedField: string
  priority: QuestionPriority
  reason: string
}

export type ProjectAnalysis = {
  projectOverview: string
  confirmedRequirements: ConfirmedRequirement[]
  unclearRequirements: UnclearRequirement[]
  missingInformation: MissingInformation[]
  unverifiedRequirements: UnverifiedRequirement[]
  contradictions: Contradiction[]
  constraints: AnalysisConstraint[]
  deadlines: AnalysisDeadline[]
  responsibilities: AnalysisResponsibility[]
  potentialDeliverables: PotentialDeliverable[]
  clarificationQuestions: ClarificationQuestion[]
}

export type AnalyzeRequestResponse = {
  success: true
  message: string
  data: ProjectAnalysis
}

export type BackendHealthResponse = {
  success: true
  message: string
  data: {
    status: 'ok'
  }
}

export type BriefItemStatus = 'confirmed' | 'unclear' | 'potential' | 'missing'

export type BriefItem = {
  id: string
  sourceId: string | null
  text: string
  status: BriefItemStatus
  evidence: string | null
  note: string | null
}

export type BriefListField =
  | 'objectives'
  | 'confirmedRequirements'
  | 'functionalRequirements'
  | 'potentialDeliverables'
  | 'constraints'
  | 'deadlines'
  | 'milestones'
  | 'responsibilities'
  | 'acceptanceCriteria'
  | 'unclearRequirements'
  | 'missingInformation'

export type ProjectBrief = {
  title: string
  overview: string
  objectives: BriefItem[]
  confirmedRequirements: BriefItem[]
  functionalRequirements: BriefItem[]
  potentialDeliverables: BriefItem[]
  constraints: BriefItem[]
  deadlines: BriefItem[]
  milestones: BriefItem[]
  responsibilities: BriefItem[]
  acceptanceCriteria: BriefItem[]
  unclearRequirements: BriefItem[]
  missingInformation: BriefItem[]
}

export type ProjectBriefResponse = {
  success: true
  message: string
  data: {
    projectBrief: ProjectBrief
  }
}

export type DeliverableChecklistItem = {
  id: string
  title: string
  description: string
  sourceRequirementId: string | null
  evidence: string | null
  status: 'pending' | 'completed'
  source: 'generated' | 'user'
}

export type GeneratedDeliverablesResponse = {
  success: true
  message: string
  data: {
    deliverables: Array<{
      id: string
      title: string
      description: string
      sourceRequirementId: string
      evidence: string
      status: 'pending'
      source: 'generated'
    }>
  }
}

export type ClientClarificationSource =
  | 'missing_information'
  | 'unclear_requirement'
  | 'contradiction'
  | 'unsupported_specification'

export type ClientClarificationQuestion = {
  id: string
  question: string
  priority: QuestionPriority
  reason: string
  relatedRequirementId: string | null
  relatedField: string | null
  sourceType: ClientClarificationSource
  evidence: string[] | null
}

export type GeneratedClarificationQuestionsResponse = {
  success: true
  message: string
  data: {
    questions: ClientClarificationQuestion[]
  }
}

export type ClarificationQuestionState = {
  resolved: boolean
  note: string
}

export type ProjectDocumentQuestion = ClientClarificationQuestion &
  ClarificationQuestionState

export type ProjectDocumentExportPayload = {
  projectDescription: string
  analysis: ProjectAnalysis
  brief: ProjectBrief
  deliverables: DeliverableChecklistItem[] | null
  questions: ProjectDocumentQuestion[] | null
}

export type ApiErrorResponse = {
  success: false
  message: string
  errors: Array<{
    code: string
    message: string
  }>
}
