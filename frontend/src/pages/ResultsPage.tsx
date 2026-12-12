import { CircleCheck, CircleHelp, CircleMinus, RotateCcw } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import InteractiveFindingCard from '../components/analysis/InteractiveFindingCard'
import Badge from '../components/common/Badge'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import EvidenceQuote from '../components/common/EvidenceQuote'
import PageHeader from '../components/common/PageHeader'
import PriorityBadge from '../components/common/PriorityBadge'
import { useBriefSession } from '../contexts/BriefSessionContext'
import { isProjectAnalysis, resolveRequirementOrDecision } from '../services/api'
import type {
  AnalysisCategory,
  ProjectAnalysis,
  TrackedDecision,
} from '../types'
import { buildTrackedDecisions, buildTrackedRequirements } from '../utils/sessionSync'

type SupplementalFinding = {
  id: string
  title: string
  detail: string
  evidence?: string[]
  modelEvidence?: string
  priority?: 'high' | 'medium' | 'low'
  relatedField?: string
  status?: 'confirmed' | 'unclear'
}

function getAnalysisFromState(state: unknown): ProjectAnalysis | null {
  if (typeof state !== 'object' || state === null || !('analysis' in state)) {
    return null
  }
  const analysis = state.analysis
  return isProjectAnalysis(analysis) ? analysis : null
}

function MissingDecisionCard({
  decision,
  canResolve,
  onSaveDecision,
  onResetDecision,
}: {
  decision: TrackedDecision
  canResolve: boolean
  onSaveDecision: (decisionId: string, answer: string) => Promise<{ resolved: boolean; reason: string }>
  onResetDecision: (decisionId: string) => void
}) {
  const [isEditing, setIsEditing] = useState(false)
  const [draftAnswer, setDraftAnswer] = useState(decision.answer)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setIsSubmitting(true)
    setErrorMessage(null)
    try {
      const result = await onSaveDecision(decision.id, draftAnswer.trim())
      if (!result.resolved) {
        setErrorMessage(result.reason)
      } else {
        setIsEditing(false)
      }
    } catch (error) {
      setErrorMessage(
        error instanceof Error && error.message.trim()
          ? error.message
          : 'Could not validate the decision answer. Try again.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <article className="grid gap-3 border-2 border-ink bg-white p-4 shadow-[3px_3px_0_0_#202020] sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={decision.status === 'resolved' ? 'confirmed' : 'missing'}>
            {decision.id}
          </Badge>
          <Badge tone={decision.status === 'resolved' ? 'confirmed' : 'missing'}>
            {decision.status === 'resolved' ? 'Decision resolved' : 'Unresolved decision'}
          </Badge>
        </div>
        <div className="flex flex-wrap gap-2">
          {canResolve && !isEditing && (
            <button
              type="button"
              onClick={() => {
                setDraftAnswer(decision.answer)
                setErrorMessage(null)
                setIsEditing(true)
              }}
              className="border-2 border-ink bg-cream px-2.5 py-1 text-xs font-bold hover:bg-yellow"
              aria-label={
                decision.status === 'resolved'
                  ? `Edit decision ${decision.id}`
                  : `Resolve decision ${decision.id}`
              }
            >
              {decision.status === 'resolved' ? 'Edit decision' : 'Record decision'}
            </button>
          )}
          {decision.status === 'resolved' && (
            <button
              type="button"
              onClick={() => {
                setIsEditing(false)
                setErrorMessage(null)
                onResetDecision(decision.id)
              }}
              className="inline-flex items-center gap-1 border-2 border-ink bg-white px-2.5 py-1 text-xs font-bold hover:bg-cream"
              aria-label={`Reset decision ${decision.id}`}
            >
              <RotateCcw size={12} aria-hidden="true" />
              Reset
            </button>
          )}
        </div>
      </div>

      <div>
        <h3 className="text-base font-extrabold">{decision.field}</h3>
        <p className="mt-1.5 text-sm leading-6 text-ink/75">{decision.reason}</p>
        {decision.dependentRequirementIds.length > 0 && (
          <p className="mt-2 text-xs font-semibold text-ink/70">
            Dependent requirements (uncertain):{' '}
            {decision.dependentRequirementIds.join(', ')}{' '}
            {decision.status === 'resolved'
              ? '— decision answered; uncertain dependency link preserved.'
              : '— blocked pending decision.'}
          </p>
        )}
        {decision.status === 'resolved' && decision.answer && (
          <p className="mt-2 border-l-4 border-confirmed bg-cream px-3 py-2 text-xs leading-5">
            <strong>User decision:</strong> {decision.answer}
          </p>
        )}
      </div>

      {isEditing && (
        <form
          onSubmit={handleSubmit}
          className="grid gap-3 border-t-2 border-ink/20 bg-cream/60 p-3"
        >
          <label className="grid gap-1 text-xs font-bold">
            Client decision for {decision.field}
            <textarea
              aria-label={`Decision answer for ${decision.id}`}
              className="w-full border-2 border-ink bg-white px-3 py-2 text-sm font-normal"
              rows={2}
              value={draftAnswer}
              onChange={(event) => setDraftAnswer(event.target.value)}
              placeholder="Enter the confirmed client decision..."
              disabled={isSubmitting}
            />
          </label>
          {errorMessage && (
            <p className="text-xs font-bold text-red-800" role="alert">
              {errorMessage}
            </p>
          )}
          <div className="flex flex-wrap gap-2">
            <Button
              type="submit"
              className="min-h-9 px-3 py-1.5 text-xs"
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Saving…' : 'Save decision'}
            </Button>
            <Button
              type="button"
              variant="quiet"
              className="min-h-9 px-3 py-1.5 text-xs"
              onClick={() => {
                setIsEditing(false)
                setErrorMessage(null)
              }}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
          </div>
        </form>
      )}
    </article>
  )
}

function SupplementalSection({
  title,
  findings,
}: {
  title: string
  findings: SupplementalFinding[]
}) {
  return (
    <section className="border-2 border-ink bg-white p-5">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-lg font-black">{title}</h2>
        <Badge tone={findings.length ? 'confirmed' : 'missing'}>{findings.length}</Badge>
      </div>
      {findings.length ? (
        <div className="grid gap-4">
          {findings.map((finding) => (
            <article
              key={finding.id}
              className="border-t-2 border-ink/15 pt-4 first:border-0 first:pt-0"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <h3 className="font-bold">{finding.title}</h3>
                <div className="flex flex-wrap gap-2">
                  {finding.status && (
                    <Badge tone={finding.status}>
                      {finding.status === 'confirmed' ? 'Verified' : 'Unclear'}
                    </Badge>
                  )}
                  {finding.priority && <PriorityBadge priority={finding.priority} />}
                </div>
              </div>
              {(finding.relatedField || finding.detail) && (
                <p className="mt-2 text-sm leading-6 text-ink/70">
                  {finding.relatedField && (
                    <span className="font-semibold">{finding.relatedField}: </span>
                  )}
                  {finding.detail}
                </p>
              )}
              {finding.evidence?.map((quote, index) => (
                <div className="mt-3" key={`${finding.id}-evidence-${index}`}>
                  <EvidenceQuote
                    quote={quote}
                    label={
                      finding.evidence?.length === 1
                        ? 'Evidence from the request'
                        : `Conflicting statement ${index + 1}`
                    }
                  />
                </div>
              ))}
              {finding.modelEvidence &&
                finding.modelEvidence !== finding.evidence?.[0] && (
                  <details className="mt-3 border-2 border-ink/20 bg-cream p-3 text-sm">
                    <summary className="cursor-pointer font-bold">
                      AI-provided quotation (not the displayed source match)
                    </summary>
                    <p className="mt-2 italic leading-6">{finding.modelEvidence}</p>
                  </details>
                )}
            </article>
          ))}
        </div>
      ) : (
        <p className="text-sm leading-6 text-ink/60">
          No supported items were identified in this section.
        </p>
      )}
    </section>
  )
}

function UnverifiedSection({ analysis }: { analysis: ProjectAnalysis }) {
  return (
    <section className="mt-6 border-2 border-ink bg-white p-5 shadow-[3px_3px_0_0_#202020]">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-black">Unverified AI findings</h2>
          <p className="mt-1 text-sm leading-6 text-ink/70">
            These claims did not pass source-evidence checks and are not confirmed requirements.
          </p>
        </div>
        <Badge tone="unverified">{analysis.unverifiedRequirements.length}</Badge>
      </div>
      {analysis.unverifiedRequirements.length ? (
        <div className="grid gap-4">
          {analysis.unverifiedRequirements.map((finding) => {
            const matchedEvidence = finding.verification.matchedEvidence
            const hasSourceMatch = finding.verification.quoteFound && matchedEvidence !== null
            const hasAiEvidence = finding.evidence !== null && finding.evidence.trim().length > 0
            return (
              <article key={`${finding.sourceType}-${finding.id}`} className="border-2 border-ink/20 p-4">
                <div className="flex flex-wrap items-start gap-2">
                  <Badge tone="unverified">
                    {finding.sourceType === 'missingInformation'
                      ? 'Missing-information claim'
                      : finding.sourceType}
                  </Badge>
                  <h3 className="font-bold">{finding.requirement}</h3>
                </div>
                <p className="mt-3 text-sm leading-6 text-ink/70">{finding.reason}</p>
                {hasSourceMatch && matchedEvidence && (
                  <div className="mt-3">
                    <EvidenceQuote
                      quote={matchedEvidence}
                      label="Matched source wording (claim not confirmed)"
                    />
                  </div>
                )}
                {hasAiEvidence && finding.evidence && (
                  <div className="mt-3 border-l-4 border-unclear bg-cream px-4 py-3">
                    <p className="mb-2 text-xs font-bold uppercase tracking-wide text-ink/60">
                      {hasSourceMatch
                        ? 'AI-provided quotation'
                        : 'AI-provided quotation not found in the request'}
                    </p>
                    <blockquote className="text-sm italic leading-6">
                      “{finding.evidence}”
                    </blockquote>
                  </div>
                )}
                {finding.evidenceQuotes?.map((quote, index) => (
                  <div
                    className="mt-3 border-l-4 border-unclear bg-cream px-4 py-3"
                    key={`${finding.id}-quote-${index}`}
                  >
                    <p className="mb-2 text-xs font-bold uppercase tracking-wide text-ink/60">
                      AI-proposed contradiction quotation (not confirmed)
                    </p>
                    <blockquote className="text-sm italic leading-6">“{quote}”</blockquote>
                  </div>
                ))}
                {!hasAiEvidence && !finding.evidenceQuotes?.length && (
                  <p className="mt-3 text-sm italic text-ink/60">
                    No AI evidence quotation was supplied.
                  </p>
                )}
              </article>
            )
          })}
        </div>
      ) : (
        <p className="text-sm leading-6 text-ink/60">No unverified AI findings were returned.</p>
      )}
    </section>
  )
}

function toSupplementalFindings(analysis: ProjectAnalysis): SupplementalFinding[][] {
  return [
    analysis.contradictions.map((item) => ({
      id: item.id,
      title: item.description,
      detail: item.reason,
      evidence: item.evidence,
      status: 'confirmed',
    })),
    analysis.constraints.map((item) => ({
      id: item.id,
      title: item.constraint,
      detail: item.verification.reason,
      evidence: item.verification.matchedEvidence
        ? [item.verification.matchedEvidence]
        : [],
      modelEvidence: item.evidence,
      status: item.status,
    })),
    analysis.deadlines.map((item) => ({
      id: item.id,
      title: item.deadline,
      detail: item.verification.reason,
      evidence: item.verification.matchedEvidence
        ? [item.verification.matchedEvidence]
        : [],
      modelEvidence: item.evidence,
      status: item.status,
    })),
    analysis.responsibilities.map((item) => ({
      id: item.id,
      title: item.responsibility,
      detail: item.verification.reason,
      evidence: item.verification.matchedEvidence
        ? [item.verification.matchedEvidence]
        : [],
      modelEvidence: item.evidence,
      status: item.status,
    })),
    analysis.potentialDeliverables.map((item) => ({
      id: item.id,
      title: item.deliverable,
      detail: item.verification.reason,
      evidence: item.verification.matchedEvidence
        ? [item.verification.matchedEvidence]
        : [],
      modelEvidence: item.evidence,
      status: item.status,
    })),
    analysis.clarificationQuestions.map((item) => ({
      id: item.id,
      title: item.question,
      detail: item.reason,
      priority: item.priority,
      relatedField: item.relatedField,
    })),
  ]
}

export default function ResultsPage() {
  const location = useLocation()
  const navigate = useNavigate()
  const {
    projectDescription,
    analysis: sessionAnalysis,
    trackedRequirements: sessionTrackedRequirements,
    trackedDecisions: sessionTrackedDecisions,
    hasUnsavedEdits,
    applyConfirmedRequirementEdit,
    applyRequirementResolution,
    resetRequirement,
    applyDecisionResolution,
    resetDecision,
    resetSession,
  } = useBriefSession()
  const stateAnalysis = getAnalysisFromState(location.state)
  const analysis = stateAnalysis ?? sessionAnalysis
  if (!analysis) {
    return (
      <>
        <PageHeader
          eyebrow="Analysis results"
          title="Review what the request tells you."
          description="Submit a project request to see its analysis here."
        />
        <EmptyState
          title="No analysis available"
          description="Run an analysis first. Results stay in the current in-memory session and are not saved to project history."
          icon={CircleHelp}
          action={<Button to="/analyze">Analyse a request</Button>}
        />
      </>
    )
  }

  const usingSession = sessionAnalysis !== null
  const trackedRequirements = usingSession
    ? sessionTrackedRequirements
    : buildTrackedRequirements(analysis, {}, {})
  const trackedDecisions = usingSession
    ? sessionTrackedDecisions
    : buildTrackedDecisions(analysis, {})
  const canPersistWithBackend = usingSession && Boolean(projectDescription)
  const relationships = analysis.requirementRelationships ?? []

  const confirmedRequirements = trackedRequirements.filter(
    (item) => item.currentClassification === 'confirmed',
  )
  const unclearRequirements = trackedRequirements.filter(
    (item) => item.currentClassification === 'unclear',
  )
  const resolvedTargetIds = new Set<string>([
    ...trackedDecisions
      .filter((decision) => decision.status === 'resolved')
      .map((decision) => decision.id),
    ...trackedRequirements
      .filter((req) => req.verificationStatus === 'clarified_by_user')
      .map((req) => req.id),
  ])

  const handleResolveUnclear = async ({
    id,
    editedText,
    category,
    answer,
    promote,
  }: {
    id: string
    editedText: string
    category: AnalysisCategory
    answer: string
    promote: boolean
  }): Promise<{ promoted: boolean; reason: string }> => {
    if (!projectDescription) {
      return { promoted: false, reason: 'Original project request is unavailable in this session.' }
    }
    if (!promote) {
      applyRequirementResolution({
        id,
        targetType: 'unclear_requirement',
        originalText:
          trackedRequirements.find((item) => item.id === id)?.originalText ?? editedText,
        currentText: editedText,
        originalClassification: 'unclear',
        currentClassification: 'unclear',
        verificationStatus: 'unresolved',
        promoted: false,
        resolved: false,
        userModified: true,
        originalCategory: null,
        currentCategory: category,
        sourceQuote:
          trackedRequirements.find((item) => item.id === id)?.sourceQuote ?? null,
        clarificationAnswer: answer || null,
        reason: 'Requirement wording updated; clarification remains unresolved.',
      })
      return { promoted: false, reason: 'Saved edit.' }
    }

    const response = await resolveRequirementOrDecision({
      projectDescription,
      analysis,
      targetId: id,
      answer,
      editedText,
      category,
    })
    const resolution = response.data.resolution
    applyRequirementResolution(resolution)
    return { promoted: resolution.promoted, reason: resolution.reason }
  }

  const handleSaveDecision = async (
    decisionId: string,
    answer: string,
  ): Promise<{ resolved: boolean; reason: string }> => {
    if (!projectDescription) {
      return { resolved: false, reason: 'Original project request is unavailable in this session.' }
    }
    const response = await resolveRequirementOrDecision({
      projectDescription,
      analysis,
      targetId: decisionId,
      answer,
    })
    const resolution = response.data.resolution
    if (resolution.resolved) {
      applyDecisionResolution(decisionId, resolution.clarificationAnswer ?? answer, true)
    }
    return { resolved: resolution.resolved, reason: resolution.reason }
  }

  const handleResetSession = () => {
    if (
      hasUnsavedEdits &&
      !window.confirm('Clear the current analysis and all requirement/brief edits?')
    ) {
      return
    }
    resetSession()
    navigate(location.pathname, { replace: true, state: null })
  }

  const supplementalTitles = [
    'Potential contradictions',
    'Explicit constraints',
    'Deadlines',
    'Responsibilities',
    'Potential deliverables',
    'Clarification questions',
  ]
  const supplementalFindings = toSupplementalFindings(analysis)

  return (
    <>
      <PageHeader
        eyebrow="Analysis results"
        title="Review what the request tells you."
        description="Review, edit, and resolve requirements while keeping original AI findings and source quotations visible."
        action={
          usingSession ? (
            <Button variant="secondary" onClick={handleResetSession}>
              <RotateCcw size={16} aria-hidden="true" />
              Reset session
            </Button>
          ) : undefined
        }
      />
      <div className="mb-6 border-2 border-ink bg-yellow/35 p-4 text-sm leading-6">
        <strong>Verification note:</strong> displayed source quotations are matched to the original
        request, with case and whitespace normalization used only when exact matching fails.
        User edits and client answers are tracked separately from original client statements.
      </div>
      <section className="mb-6 border-2 border-ink bg-white p-5 shadow-[3px_3px_0_0_#202020]">
        <h2 className="text-sm font-bold uppercase tracking-wide text-ink/55">Project overview</h2>
        <p className="mt-2 text-lg leading-7">{analysis.projectOverview}</p>
      </section>
      <div className="grid gap-5 xl:grid-cols-3">
        <section className="flex flex-col border-2 border-ink bg-white">
          <header className="flex items-center gap-3 border-b-2 border-ink bg-confirmed p-4">
            <CircleCheck size={21} aria-hidden="true" />
            <h2 className="text-lg font-black">Confirmed</h2>
            <span className="ml-auto border-2 border-ink bg-white px-2 py-0.5 text-xs font-bold">
              {confirmedRequirements.length}
            </span>
          </header>
          <div className="grid flex-1 content-start gap-4 p-4">
            {confirmedRequirements.length ? (
              confirmedRequirements.map((req) => (
                <InteractiveFindingCard
                  key={req.id}
                  requirement={req}
                  relationships={relationships.filter(
                    (rel) => rel.sourceId === req.id || rel.targetId === req.id,
                  )}
                  resolvedTargetIds={resolvedTargetIds}
                  canPersistWithBackend={canPersistWithBackend}
                  onSaveConfirmedEdit={applyConfirmedRequirementEdit}
                  onResolveUnclear={handleResolveUnclear}
                  onReset={resetRequirement}
                />
              ))
            ) : (
              <EmptyState
                compact
                title="No confirmed items"
                description="No sufficiently clear requirements were identified."
                icon={CircleCheck}
              />
            )}
          </div>
        </section>

        <section className="flex flex-col border-2 border-ink bg-white">
          <header className="flex items-center gap-3 border-b-2 border-ink bg-unclear p-4">
            <CircleHelp size={21} aria-hidden="true" />
            <h2 className="text-lg font-black">Unclear</h2>
            <span className="ml-auto border-2 border-ink bg-white px-2 py-0.5 text-xs font-bold">
              {unclearRequirements.length}
            </span>
          </header>
          <div className="grid flex-1 content-start gap-4 p-4">
            {unclearRequirements.length ? (
              unclearRequirements.map((req) => (
                <InteractiveFindingCard
                  key={req.id}
                  requirement={req}
                  relationships={relationships.filter(
                    (rel) => rel.sourceId === req.id || rel.targetId === req.id,
                  )}
                  resolvedTargetIds={resolvedTargetIds}
                  canPersistWithBackend={canPersistWithBackend}
                  onSaveConfirmedEdit={applyConfirmedRequirementEdit}
                  onResolveUnclear={handleResolveUnclear}
                  onReset={resetRequirement}
                />
              ))
            ) : (
              <EmptyState
                compact
                title="No unclear items"
                description="No ambiguous requirements were identified."
                icon={CircleHelp}
              />
            )}
          </div>
        </section>

        <section className="flex flex-col border-2 border-ink bg-white">
          <header className="flex items-center gap-3 border-b-2 border-ink bg-missing p-4">
            <CircleMinus size={21} aria-hidden="true" />
            <h2 className="text-lg font-black">Missing</h2>
            <span className="ml-auto border-2 border-ink bg-white px-2 py-0.5 text-xs font-bold">
              {trackedDecisions.length}
            </span>
          </header>
          <div className="grid flex-1 content-start gap-4 p-4">
            {trackedDecisions.length ? (
              trackedDecisions.map((decision) => (
                <MissingDecisionCard
                  key={decision.id}
                  decision={decision}
                  canResolve={canPersistWithBackend}
                  onSaveDecision={handleSaveDecision}
                  onResetDecision={resetDecision}
                />
              ))
            ) : (
              <EmptyState
                compact
                title="No missing items"
                description="No relevant missing information was identified."
                icon={CircleMinus}
              />
            )}
          </div>
        </section>
      </div>
      <UnverifiedSection analysis={analysis} />
      {relationships.length > 0 && (
        <div className="mt-6">
          <SupplementalSection
            title="Requirement relationships"
            findings={relationships.map((rel) => {
              const targetResolved = resolvedTargetIds.has(rel.targetId)
              const resolvedNote =
                targetResolved && rel.type === 'blocked_by_unresolved'
                  ? ' Decision answered; uncertain dependency relationship preserved.'
                  : ''
              return {
                id: rel.id,
                title: `${rel.sourceId} → ${rel.targetId} (${rel.type.replace(/_/g, ' ')})`,
                detail: `${rel.description} ${rel.verification.reason}${resolvedNote}`,
                evidence: rel.verification.matchedEvidence
                  ? [rel.verification.matchedEvidence]
                  : [],
                status: rel.status === 'confirmed' ? 'confirmed' : 'unclear',
              }
            })}
          />
        </div>
      )}
      <div className="mt-6 grid gap-5 lg:grid-cols-2">
        {supplementalFindings.map((findings, index) => (
          <SupplementalSection
            key={supplementalTitles[index]}
            title={supplementalTitles[index]}
            findings={findings}
          />
        ))}
      </div>
    </>
  )
}
