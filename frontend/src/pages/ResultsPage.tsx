import { CircleCheck, CircleHelp, CircleMinus } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useLocation } from 'react-router-dom'
import Badge from '../components/common/Badge'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import EvidenceQuote from '../components/common/EvidenceQuote'
import PageHeader from '../components/common/PageHeader'
import PriorityBadge from '../components/common/PriorityBadge'
import RequirementCard from '../components/common/RequirementCard'
import { useBriefSession } from '../contexts/BriefSessionContext'
import { isProjectAnalysis } from '../services/api'
import type { ProjectAnalysis, Requirement } from '../types'

type DisplayFinding = Omit<Requirement, 'category'>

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

function FindingsSection({
  title,
  description,
  tone,
  icon: Icon,
  category,
  findings,
}: {
  title: string
  description: string
  tone: string
  icon: LucideIcon
  category: Requirement['category']
  findings: DisplayFinding[]
}) {
  return (
    <section className="flex flex-col border-2 border-ink bg-white">
      <header className={`flex items-center gap-3 border-b-2 border-ink p-4 ${tone}`}>
        <Icon size={21} aria-hidden="true" />
        <h2 className="text-lg font-black">{title}</h2>
        <span className="ml-auto border-2 border-ink bg-white px-2 py-0.5 text-xs font-bold">
          {findings.length}
        </span>
      </header>
      <div className="grid flex-1 content-start gap-4 p-4">
        {findings.length ? (
          findings.map((finding) => (
            <RequirementCard
              key={finding.id}
              requirement={{ ...finding, category }}
            />
          ))
        ) : (
          <EmptyState
            compact
            title={`No ${title.toLowerCase()} items`}
            description={description}
            icon={Icon}
          />
        )}
      </div>
    </section>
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
  const { analysis: sessionAnalysis } = useBriefSession()
  const analysis = getAnalysisFromState(location.state) ?? sessionAnalysis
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

  const confirmedFindings: DisplayFinding[] = analysis.confirmedRequirements.map((item) => ({
    id: item.id,
    title: item.requirement,
    detail: `Category: ${item.category}. ${item.verification.reason}`,
    evidence: item.verification.matchedEvidence ?? undefined,
    evidenceLabel: 'Matched original text',
    modelEvidence: item.evidence,
  }))
  const unclearFindings: DisplayFinding[] = analysis.unclearRequirements.map((item) => ({
    id: item.id,
    title: item.requirement,
    detail: `${item.reason} ${item.verification.reason}`,
    evidence: item.verification.matchedEvidence ?? undefined,
    evidenceLabel: 'Matched original text',
    modelEvidence: item.evidence,
  }))
  const missingFindings: DisplayFinding[] = analysis.missingInformation.map((item) => ({
    id: item.id,
    title: item.field,
    detail: item.reason,
  }))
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
        description="Review the analysis before using it as a project brief. Confirm important details with the client."
      />
      <div className="mb-6 border-2 border-ink bg-yellow/35 p-4 text-sm leading-6">
        <strong>Verification note:</strong> displayed source quotations are matched to the original
        request, with case and whitespace normalization used only when exact matching fails.
        Matching does not prove that an interpretation is correct; review the claims with the client.
      </div>
      <section className="mb-6 border-2 border-ink bg-white p-5 shadow-[3px_3px_0_0_#202020]">
        <h2 className="text-sm font-bold uppercase tracking-wide text-ink/55">Project overview</h2>
        <p className="mt-2 text-lg leading-7">{analysis.projectOverview}</p>
      </section>
      <div className="grid gap-5 xl:grid-cols-3">
        <FindingsSection
          title="Confirmed"
          description="No sufficiently clear requirements were identified."
          icon={CircleCheck}
          tone="bg-confirmed"
          category="confirmed"
          findings={confirmedFindings}
        />
        <FindingsSection
          title="Unclear"
          description="No ambiguous requirements were identified."
          icon={CircleHelp}
          tone="bg-unclear"
          category="unclear"
          findings={unclearFindings}
        />
        <FindingsSection
          title="Missing"
          description="No relevant missing information was identified."
          icon={CircleMinus}
          tone="bg-missing"
          category="missing"
          findings={missingFindings}
        />
      </div>
      <UnverifiedSection analysis={analysis} />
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
