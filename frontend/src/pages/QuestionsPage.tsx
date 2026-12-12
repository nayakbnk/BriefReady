import { Clipboard, MessageSquareText } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import Badge from '../components/common/Badge'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import LoadingState from '../components/common/LoadingState'
import PageHeader from '../components/common/PageHeader'
import PriorityBadge from '../components/common/PriorityBadge'
import { useBriefSession } from '../contexts/BriefSessionContext'
import { requestClarificationQuestions } from '../services/analysisArtifactsApi'
import type { ClientClarificationQuestion, QuestionPriority } from '../types'

type PriorityFilter = 'all' | QuestionPriority

const priorityOrder: QuestionPriority[] = ['high', 'medium', 'low']
const priorityFilters: PriorityFilter[] = ['all', ...priorityOrder]

function questionsText(questions: ClientClarificationQuestion[]): string {
  if (!questions.length) return 'No clarification questions.'
  return questions
    .map(
      (item) =>
        `[${item.priority.toUpperCase()}] ${item.question}\nReason: ${item.reason}`,
    )
    .join('\n\n')
}

export default function QuestionsPage() {
  const {
    projectDescription,
    analysis,
    generatedClarificationQuestions,
    clarificationQuestionStates,
    activeResolutions,
    setGeneratedClarificationQuestions,
    updateClarificationQuestionState,
  } = useBriefSession()
  const [filter, setFilter] = useState<PriorityFilter>('all')
  const [isLoading, setIsLoading] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [copyMessage, setCopyMessage] = useState<string | null>(null)
  const [retryCount, setRetryCount] = useState(0)
  const requests = useRef(
    new Map<string, Promise<ClientClarificationQuestion[]>>(),
  )
  const generationKey =
    projectDescription && analysis
      ? `${projectDescription}\u0000${JSON.stringify(analysis)}\u0000${JSON.stringify(activeResolutions ?? null)}`
      : null

  useEffect(() => {
    if (!projectDescription || !analysis || generatedClarificationQuestions || !generationKey) {
      return
    }

    let active = true
    setIsLoading(true)
    setLoadError(null)
    let pending = requests.current.get(generationKey)
    if (!pending) {
      pending = requestClarificationQuestions(
        projectDescription,
        analysis,
        activeResolutions,
      ).then((response) => response.data.questions)
      requests.current.set(generationKey, pending)
    }

    pending.then(
      (questions) => {
        if (active) {
          setGeneratedClarificationQuestions(questions)
          setIsLoading(false)
        }
      },
      (error: unknown) => {
        if (active) {
          requests.current.delete(generationKey)
          setLoadError(
            error instanceof Error && error.message.trim()
              ? error.message
              : 'BriefReady could not generate clarification questions. Check your connection and try again.',
          )
          setIsLoading(false)
        }
      },
    )
    return () => {
      active = false
    }
  }, [
    activeResolutions,
    analysis,
    generatedClarificationQuestions,
    generationKey,
    projectDescription,
    retryCount,
    setGeneratedClarificationQuestions,
  ])

  const questions = generatedClarificationQuestions ?? []
  const counts = useMemo(
    () => ({
      all: questions.length,
      high: questions.filter((item) => item.priority === 'high').length,
      medium: questions.filter((item) => item.priority === 'medium').length,
      low: questions.filter((item) => item.priority === 'low').length,
      resolved: questions.filter(
        (item) => clarificationQuestionStates[item.id]?.resolved ?? false,
      ).length,
    }),
    [clarificationQuestionStates, questions],
  )
  const filteredQuestions =
    filter === 'all'
      ? questions
      : questions.filter((item) => item.priority === filter)

  const handleCopyAll = async () => {
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard access is unavailable.')
      await navigator.clipboard.writeText(questionsText(questions))
      setCopyMessage('All questions copied to clipboard.')
    } catch {
      setCopyMessage('Could not access the clipboard. Select and copy the questions manually.')
    }
  }

  const copyQuestion = async (item: ClientClarificationQuestion) => {
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard access is unavailable.')
      await navigator.clipboard.writeText(item.question)
      setCopyMessage('Question copied to clipboard.')
    } catch {
      setCopyMessage('Could not access the clipboard. Select and copy the question manually.')
    }
  }

  if (!analysis || !projectDescription) {
    return (
      <>
        <PageHeader
          eyebrow="Client questions"
          title="Make the next conversation count."
          description="Questions are generated only from missing, unclear, contradictory, or unsupported source-backed findings."
        />
        <EmptyState
          icon={MessageSquareText}
          title="No analysis available"
          description="Analyse a client request first. Clarification questions will be generated from the verified findings in that session."
          action={<Button to="/analyze">Analyse a request</Button>}
        />
      </>
    )
  }

  if (!generatedClarificationQuestions) {
    return (
      <>
        <PageHeader
          eyebrow="Client questions"
          title="Preparing clarification questions."
          description="The question list is generated from verified uncertainty; the original analysis remains unchanged."
        />
        {isLoading && <LoadingState label="Generating questions from verified findings…" />}
        {loadError && (
          <div className="border-2 border-ink bg-unclear/60 p-5" role="alert">
            <p className="text-sm leading-6">{loadError}</p>
            <Button className="mt-3" onClick={() => setRetryCount((count) => count + 1)}>
              Try again
            </Button>
          </div>
        )}
      </>
    )
  }

  const resolutionProgress = questions.length
    ? Math.round((counts.resolved / questions.length) * 100)
    : 0
  const summaryCards: Array<{
    label: string
    count: number
    priority: QuestionPriority | null
  }> = [
    { label: 'Total questions', count: counts.all, priority: null },
    { label: 'High priority', count: counts.high, priority: 'high' },
    { label: 'Medium priority', count: counts.medium, priority: 'medium' },
    { label: 'Low priority', count: counts.low, priority: 'low' },
  ]

  return (
    <>
      <PageHeader
        eyebrow="Client questions"
        title="Make the next conversation count."
        description="Use source-grounded questions to resolve uncertainty before scope and delivery decisions are finalized."
        action={
          <Button onClick={handleCopyAll}>
            <Clipboard size={16} aria-hidden="true" />
            Copy all questions
          </Button>
        }
      />

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {summaryCards.map(({ label, count, priority }) => (
          <div key={label} className="border-2 border-ink bg-white p-4">
            <p className="text-xs font-extrabold uppercase tracking-wide text-ink/60">{label}</p>
            <div className="mt-2 flex items-center justify-between">
              <span className="text-2xl font-black">{count}</span>
              {priority && (
                <Badge tone={priority}>{priority}</Badge>
              )}
            </div>
          </div>
        ))}
      </section>

      <section className="mt-5 border-2 border-ink bg-cream p-4">
        <div className="flex items-center justify-between gap-3 text-sm font-bold">
          <span>Resolution progress</span>
          <span>
            {counts.resolved} / {counts.all} resolved ({resolutionProgress}%)
          </span>
        </div>
        <div
          className="mt-2 h-4 border-2 border-ink bg-white"
          role="progressbar"
          aria-label="Clarification questions resolution progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={resolutionProgress}
        >
          <div
            className="h-full bg-confirmed transition-[width]"
            style={{ width: `${resolutionProgress}%` }}
          />
        </div>
      </section>

      {copyMessage && (
        <p className="mt-4 text-sm font-bold" role="status">{copyMessage}</p>
      )}

      <div className="mt-6 flex flex-wrap items-center gap-2" aria-label="Filter by priority">
        {priorityFilters.map((priority) => (
          <button
            key={priority}
            type="button"
            className={`min-h-10 border-2 border-ink px-4 text-sm font-bold ${
              filter === priority ? 'bg-yellow shadow-[2px_2px_0_0_#202020]' : 'bg-white'
            }`}
            aria-pressed={filter === priority}
            onClick={() => setFilter(priority)}
          >
            {priority === 'all' ? `All (${counts.all})` : `${priority} (${counts[priority]})`}
          </button>
        ))}
      </div>

      {questions.length === 0 ? (
        <div className="mt-5">
          <EmptyState
            icon={MessageSquareText}
            title="No clarification questions needed"
            description="The verified analysis did not identify missing information, unclear requirements, supported contradictions, or source-backed unsupported specifications."
          />
        </div>
      ) : filteredQuestions.length === 0 ? (
        <p className="mt-5 border-2 border-dashed border-ink/40 bg-white p-5 text-sm">
          No {filter}-priority questions.
        </p>
      ) : (
        <div className="mt-5 grid gap-4">
          {filteredQuestions.map((item) => {
            const state = clarificationQuestionStates[item.id] ?? {
              resolved: false,
              note: '',
            }
            return (
              <article
                key={item.id}
                className={`border-2 border-ink p-5 shadow-[3px_3px_0_0_#202020] ${
                  state.resolved ? 'bg-confirmed/25' : 'bg-white'
                }`}
              >
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="flex flex-wrap items-center gap-2">
                    <PriorityBadge priority={item.priority} />
                    <Badge tone={state.resolved ? 'confirmed' : 'missing'}>
                      {state.resolved ? 'Resolved' : 'Unresolved'}
                    </Badge>
                    <Badge tone="neutral">
                      {item.sourceType.replace(/_/g, ' ')}
                    </Badge>
                  </div>
                  <Button
                    variant="secondary"
                    className="min-h-9 px-3 py-1.5 text-xs shadow-none"
                    onClick={() => copyQuestion(item)}
                    aria-label={`Copy question ${item.id}`}
                  >
                    <Clipboard size={14} aria-hidden="true" />
                    Copy question
                  </Button>
                </div>
                <h2 className={`mt-4 text-lg font-black ${state.resolved ? 'line-through' : ''}`}>
                  {item.question}
                </h2>
                <p className="mt-2 text-sm leading-6 text-ink/70">
                  <strong>Reason for asking:</strong> {item.reason}
                </p>
                {(item.relatedField || item.relatedRequirementId) && (
                  <p className="mt-2 text-xs font-semibold text-ink/60">
                    {item.relatedField
                      ? `${
                          item.sourceType === 'missing_information'
                            ? 'Missing field'
                            : 'Related field'
                        }: ${item.relatedField}`
                      : `Related requirement: ${item.relatedRequirementId}`}
                  </p>
                )}
                {item.evidence?.map((quote, index) => (
                  <blockquote
                    key={`${item.id}-evidence-${index}`}
                    className="mt-3 border-l-4 border-confirmed bg-cream px-3 py-2 text-sm italic leading-6"
                  >
                    “{quote}”
                    <span className="mt-1 block text-xs not-italic text-ink/55">
                      Evidence from the original request
                    </span>
                  </blockquote>
                ))}
                <div className="mt-4 grid gap-3 border-t-2 border-ink/15 pt-4 sm:grid-cols-[auto_1fr] sm:items-start">
                  <label className="flex items-center gap-2 text-sm font-bold">
                    <input
                      type="checkbox"
                      className="h-5 w-5 accent-[#202020]"
                      checked={state.resolved}
                      onChange={(event) =>
                        updateClarificationQuestionState(item.id, {
                          resolved: event.target.checked,
                        })
                      }
                    />
                    Mark resolved
                  </label>
                  <label className="grid gap-1 text-sm font-bold">
                    Your note
                    <textarea
                      className="w-full border-2 border-ink bg-white px-3 py-2 text-sm font-normal leading-6"
                      rows={2}
                      value={state.note}
                      onChange={(event) =>
                        updateClarificationQuestionState(item.id, {
                          note: event.target.value,
                        })
                      }
                      aria-label={`Note for ${item.id}`}
                      placeholder="Session-only note"
                    />
                  </label>
                </div>
              </article>
            )
          })}
        </div>
      )}

      <p className="mt-5 text-xs leading-5 text-ink/55">
        Resolution states and notes stay in this session and do not modify verified analysis.{' '}
        <Link className="font-bold underline" to="/results">Review verified analysis</Link>.
      </p>
    </>
  )
}
