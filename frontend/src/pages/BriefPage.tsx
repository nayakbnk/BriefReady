import {
  Clipboard,
  Download,
  FileText,
  Plus,
  RotateCcw,
  Trash2,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import Badge from '../components/common/Badge'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import LoadingState from '../components/common/LoadingState'
import PageHeader from '../components/common/PageHeader'
import { useBriefSession } from '../contexts/BriefSessionContext'
import {
  requestClarificationQuestions,
  requestDeliverables,
} from '../services/analysisArtifactsApi'
import { requestProjectBrief } from '../services/briefApi'
import {
  exportProjectDocument,
  type DocumentExportFormat,
} from '../services/documentExportApi'
import type {
  BriefItem,
  BriefListField,
  ProjectBrief,
} from '../types'
import { resolveInitialQuestionStates } from '../utils/sessionSync'

const listSections: Array<{
  field: BriefListField
  title: string
  description: string
}> = [
  { field: 'objectives', title: 'Objectives', description: 'Intended project outcomes.' },
  {
    field: 'confirmedRequirements',
    title: 'Confirmed requirements',
    description: 'Requirements re-verified against the original client request.',
  },
  {
    field: 'functionalRequirements',
    title: 'Functional requirements',
    description: 'Verified requirements describing project functions.',
  },
  {
    field: 'potentialDeliverables',
    title: 'Potential deliverables',
    description: 'Possible outputs, not yet agreed as final deliverables.',
  },
  { field: 'constraints', title: 'Constraints', description: 'Explicitly stated project limits.' },
  { field: 'deadlines', title: 'Deadlines', description: 'Dates and timing found in the request.' },
  { field: 'milestones', title: 'Milestones', description: 'Milestones are not specified unless listed.' },
  {
    field: 'responsibilities',
    title: 'Responsibilities',
    description: 'Responsibilities found in the request.',
  },
  {
    field: 'acceptanceCriteria',
    title: 'Acceptance criteria',
    description: 'Criteria remain unconfirmed unless stated in the request.',
  },
  {
    field: 'unclearRequirements',
    title: 'Unclear requirements',
    description: 'Ambiguous items kept separate from confirmed requirements.',
  },
  {
    field: 'missingInformation',
    title: 'Missing information',
    description: 'Information that still needs to be confirmed.',
  },
]

let nextUserItemId = 0

function formatBrief(brief: ProjectBrief): string {
  const lines = [`# ${brief.title}`, '', '## Project overview', brief.overview]

  for (const section of listSections) {
    lines.push('', `## ${section.title}`)
    if (!brief[section.field].length) {
      lines.push('To be confirmed')
      continue
    }

    for (const item of brief[section.field]) {
      lines.push(`- ${item.text} [${item.status}]`)
      if (item.note) lines.push(`  Note: ${item.note}`)
      if (item.evidence) lines.push(`  Evidence: “${item.evidence}”`)
    }
  }

  return lines.join('\n')
}

function ScalarSection({
  field,
  title,
  value,
  generatedValue,
  onChange,
  onReset,
}: {
  field: 'title' | 'overview'
  title: string
  value: string
  generatedValue: string
  onChange: (value: string) => void
  onReset: () => void
}) {
  const isEdited = value !== generatedValue
  const isTitle = field === 'title'

  return (
    <section className="border-2 border-ink bg-white p-5 shadow-[3px_3px_0_0_#202020]">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-black">{title}</h2>
          {isEdited && <p className="mt-1 text-xs font-bold uppercase tracking-wide">Edited by you</p>}
        </div>
        <Button
          variant="secondary"
          className="min-h-9 px-3 py-1.5 text-xs shadow-none"
          onClick={onReset}
          disabled={!isEdited}
          aria-label={`Reset ${title.toLowerCase()}`}
        >
          <RotateCcw size={14} aria-hidden="true" />
          Reset section
        </Button>
      </div>
      {isTitle ? (
        <input
          aria-label={title}
          className="w-full border-2 border-ink bg-cream px-3 py-2 text-sm leading-6"
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
      ) : (
        <textarea
          aria-label={title}
          className="w-full border-2 border-ink bg-cream px-3 py-2 text-sm leading-6"
          rows={4}
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
      {value === 'To be confirmed' && (
        <p className="mt-2 text-xs font-bold uppercase tracking-wide text-ink/60">
          To be confirmed
        </p>
      )}
    </section>
  )
}

function EditableListSection({
  field,
  title,
  description,
  items,
  generatedItems,
  onChange,
  onReset,
}: {
  field: BriefListField
  title: string
  description: string
  items: BriefItem[]
  generatedItems: BriefItem[]
  onChange: (items: BriefItem[]) => void
  onReset: () => void
}) {
  const generatedById = new Map(generatedItems.map((item) => [item.id, item]))
  const hasChanges = JSON.stringify(items) !== JSON.stringify(generatedItems)
  const addItem = () => {
    nextUserItemId += 1
    onChange([
      ...items,
      {
        id: `user-${nextUserItemId}`,
        sourceId: null,
        text: '',
        status: 'missing',
        evidence: null,
        note: 'User-added content; not verified against the original request.',
      },
    ])
  }

  return (
    <section className="border-2 border-ink bg-white p-5" data-brief-field={field}>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-black">{title}</h2>
          <p className="mt-1 text-sm leading-6 text-ink/65">{description}</p>
          {hasChanges && (
            <p className="mt-1 text-xs font-bold uppercase tracking-wide">Edited by you</p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            className="min-h-9 px-3 py-1.5 text-xs shadow-none"
            onClick={onReset}
            disabled={!hasChanges}
            aria-label={`Reset ${title.toLowerCase()}`}
          >
            <RotateCcw size={14} aria-hidden="true" />
            Reset section
          </Button>
          <Button
            variant="secondary"
            className="min-h-9 px-3 py-1.5 text-xs shadow-none"
            onClick={addItem}
            aria-label={`Add ${title.toLowerCase()} item`}
          >
            <Plus size={14} aria-hidden="true" />
            Add item
          </Button>
        </div>
      </div>

      {items.length ? (
        <div className="grid gap-3">
          {items.map((item, index) => {
            const wasGenerated = generatedById.get(item.id)
            const itemWasEdited = wasGenerated !== undefined && wasGenerated.text !== item.text
            const isUserAdded = item.id.startsWith('user-')
            return (
              <article key={item.id} className="border-2 border-ink/20 bg-cream/60 p-3">
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge
                      tone={
                        item.status === 'confirmed'
                          ? 'confirmed'
                          : item.status === 'unclear'
                            ? 'unclear'
                            : 'missing'
                      }
                    >
                      {item.status === 'potential' ? 'Potential' : item.status}
                    </Badge>
                    {itemWasEdited && (
                      <span className="text-xs font-bold uppercase tracking-wide">Edited by you</span>
                    )}
                    {isUserAdded && (
                      <span className="text-xs font-bold uppercase tracking-wide">User-added</span>
                    )}
                  </div>
                  {isUserAdded && (
                    <button
                      type="button"
                      className="inline-flex items-center gap-1 border-2 border-ink bg-white px-2 py-1 text-xs font-bold"
                      onClick={() => onChange(items.filter((entry) => entry.id !== item.id))}
                      aria-label={`Remove user-added ${title.toLowerCase()} item ${index + 1}`}
                    >
                      <Trash2 size={13} aria-hidden="true" />
                      Remove
                    </button>
                  )}
                </div>
                <textarea
                  aria-label={`${title} item ${index + 1}`}
                  className="w-full resize-y border-2 border-ink bg-white px-3 py-2 text-sm leading-6"
                  rows={2}
                  value={item.text}
                  onChange={(event) =>
                    onChange(
                      items.map((entry) =>
                        entry.id === item.id ? { ...entry, text: event.target.value } : entry,
                      ),
                    )
                  }
                />
                {item.note && <p className="mt-2 text-xs leading-5 text-ink/65">{item.note}</p>}
                {item.evidence && (
                  <blockquote className="mt-3 border-l-4 border-confirmed bg-white px-3 py-2 text-sm italic leading-6">
                    “{item.evidence}”
                    <span className="mt-1 block text-xs not-italic text-ink/55">
                      Evidence from the original request
                    </span>
                  </blockquote>
                )}
              </article>
            )
          })}
        </div>
      ) : (
        <p className="border-t border-ink/15 pt-3 text-sm text-ink/60">
          No entries. Add an item only when you have information to include.
        </p>
      )}
    </section>
  )
}

export default function BriefPage() {
  const {
    projectDescription,
    analysis,
    generatedBrief,
    editedBrief,
    editedDeliverables,
    generatedClarificationQuestions,
    clarificationQuestionStates,
    trackedRequirements,
    trackedDecisions,
    activeResolutions,
    hasUnsavedEdits,
    setGeneratedBrief,
    setGeneratedDeliverables,
    setGeneratedClarificationQuestions,
    setEditedBrief,
  } = useBriefSession()
  const [isLoading, setIsLoading] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [copyMessage, setCopyMessage] = useState<string | null>(null)
  const [exportMessage, setExportMessage] = useState<string | null>(null)
  const [exportError, setExportError] = useState<string | null>(null)
  const [isExporting, setIsExporting] = useState<DocumentExportFormat | null>(null)
  const [retryCount, setRetryCount] = useState(0)
  const requestPromises = useRef(new Map<string, Promise<ProjectBrief>>())
  const exportInProgress = useRef(false)
  const generationKey =
    projectDescription && analysis
      ? `${projectDescription}\u0000${JSON.stringify(analysis)}\u0000${JSON.stringify(activeResolutions ?? null)}`
      : null

  useEffect(() => {
    if (!projectDescription || !analysis || generatedBrief || !generationKey) {
      return
    }

    let active = true
    setIsLoading(true)
    setLoadError(null)
    let promise = requestPromises.current.get(generationKey)
    if (!promise) {
      promise = requestProjectBrief(
        projectDescription,
        analysis,
        activeResolutions,
      ).then((response) => response.data.projectBrief)
      requestPromises.current.set(generationKey, promise)
    }

    promise.then(
      (brief) => {
        if (active) {
          setGeneratedBrief(brief)
          setIsLoading(false)
        }
      },
      (error: unknown) => {
        if (active) {
          requestPromises.current.delete(generationKey)
          setLoadError(
            error instanceof Error && error.message.trim()
              ? error.message
              : 'BriefReady could not generate the brief. Check your connection and try again.',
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
    generatedBrief,
    generationKey,
    projectDescription,
    retryCount,
    setGeneratedBrief,
  ])

  if (!projectDescription || !analysis) {
    return (
      <>
        <PageHeader
          eyebrow="Project brief"
          title="Build a brief from verified findings."
          description="The editable document is generated only from the verified analysis in this session."
        />
        <EmptyState
          title="No analysis available"
          description="Analyse a client request first. BriefReady will create the brief from the verified findings, not by re-analysing the request."
          icon={FileText}
          action={<Button to="/analyze">Analyse a request</Button>}
        />
      </>
    )
  }

  if (!generatedBrief || !editedBrief) {
    return (
      <>
        <PageHeader
          eyebrow="Project brief"
          title="Preparing your project brief."
          description="Only findings re-verified against the original request can appear as confirmed."
        />
        {isLoading && <LoadingState label="Generating a brief from verified analysis…" />}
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

  const updateScalar = (field: 'title' | 'overview', value: string) => {
    setEditedBrief({ ...editedBrief, [field]: value })
  }
  const updateList = (field: BriefListField, items: BriefItem[]) => {
    setEditedBrief({ ...editedBrief, [field]: items })
  }
  const resetScalar = (field: 'title' | 'overview') => {
    setEditedBrief({ ...editedBrief, [field]: generatedBrief[field] })
  }
  const resetList = (field: BriefListField) => {
    setEditedBrief({ ...editedBrief, [field]: generatedBrief[field] })
  }

  const handleCopy = async () => {
    try {
      if (!navigator.clipboard?.writeText) {
        throw new Error('Clipboard access is unavailable.')
      }
      await navigator.clipboard.writeText(formatBrief(editedBrief))
      setCopyMessage('Brief copied to clipboard.')
    } catch {
      setCopyMessage('Could not access the clipboard. Select and copy the brief manually.')
    }
  }

  const handleExport = async (format: DocumentExportFormat) => {
    if (exportInProgress.current) return
    exportInProgress.current = true
    setIsExporting(format)
    setExportError(null)
    setExportMessage(null)
    try {
      let exportDeliverables = editedDeliverables
      if (exportDeliverables === null) {
        const response = await requestDeliverables(
          projectDescription,
          analysis,
          activeResolutions,
        )
        exportDeliverables = response.data.deliverables.map((item) => ({ ...item }))
        setGeneratedDeliverables(exportDeliverables)
      }

      let exportQuestions = generatedClarificationQuestions
      let effectiveQuestionStates = clarificationQuestionStates
      if (exportQuestions === null) {
        const response = await requestClarificationQuestions(
          projectDescription,
          analysis,
        )
        exportQuestions = response.data.questions
        effectiveQuestionStates = resolveInitialQuestionStates(
          exportQuestions,
          trackedRequirements,
          trackedDecisions,
        )
        setGeneratedClarificationQuestions(exportQuestions)
      }

      await exportProjectDocument(format, {
        projectDescription,
        analysis,
        brief: editedBrief,
        deliverables: exportDeliverables,
        questions: exportQuestions.map((question) => ({
            ...question,
            ...(effectiveQuestionStates[question.id] ?? {
              resolved: false,
              note: '',
            }),
          })),
        ...(activeResolutions ? { resolutions: activeResolutions } : {}),
      })
      setExportMessage(`${format.toUpperCase()} download started.`)
    } catch (error: unknown) {
      setExportError(
        error instanceof Error && error.message.trim()
          ? error.message
          : `BriefReady could not export the ${format.toUpperCase()} document. Try again.`,
      )
    } finally {
      exportInProgress.current = false
      setIsExporting(null)
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="Editable project brief"
        title="A working project document."
        description="Edit the generated wording while keeping source evidence and unknowns visible. Your edits stay in this browser session only."
        action={
          <div className="flex flex-wrap gap-2" aria-busy={isExporting !== null}>
            <Button
              variant="secondary"
              onClick={() => handleExport('pdf')}
              disabled={isExporting !== null}
              aria-label="Download project brief as PDF"
            >
              <Download size={16} aria-hidden="true" />
              {isExporting === 'pdf' ? 'Preparing PDF…' : 'Download PDF'}
            </Button>
            <Button
              variant="secondary"
              onClick={() => handleExport('docx')}
              disabled={isExporting !== null}
              aria-label="Download project brief as DOCX"
            >
              <Download size={16} aria-hidden="true" />
              {isExporting === 'docx' ? 'Preparing DOCX…' : 'Download DOCX'}
            </Button>
            <Button onClick={handleCopy}>
              <Clipboard size={16} aria-hidden="true" />
              Copy entire brief
            </Button>
          </div>
        }
      />

      {isExporting && (
        <p className="sr-only" role="status">
          Preparing {isExporting.toUpperCase()} document for download.
        </p>
      )}
      {exportError && (
        <p className="mb-5 border-2 border-ink bg-unclear/60 p-3 text-sm font-bold" role="alert">
          {exportError}
        </p>
      )}
      {exportMessage && (
        <p className="mb-5 text-sm font-bold" role="status">
          {exportMessage}
        </p>
      )}

      <div className="mb-5 flex flex-wrap items-center justify-between gap-3 border-2 border-ink bg-yellow/30 p-4 text-sm">
        <p>
          <strong>{hasUnsavedEdits ? 'Unsaved edits' : 'Generated brief'}</strong>
          <span className="ml-2">Edits are not stored after this session.</span>
        </p>
        <Link className="font-bold underline underline-offset-4" to="/results">
          Return to verified analysis
        </Link>
      </div>
      {copyMessage && (
        <p className="mb-5 text-sm font-bold" role="status">
          {copyMessage}
        </p>
      )}

      <div className="grid gap-5">
        <ScalarSection
          field="title"
          title="Brief title"
          value={editedBrief.title}
          generatedValue={generatedBrief.title}
          onChange={(value) => updateScalar('title', value)}
          onReset={() => resetScalar('title')}
        />
        <ScalarSection
          field="overview"
          title="Project overview"
          value={editedBrief.overview}
          generatedValue={generatedBrief.overview}
          onChange={(value) => updateScalar('overview', value)}
          onReset={() => resetScalar('overview')}
        />
        {listSections.map((section) => (
          <EditableListSection
            key={section.field}
            {...section}
            items={editedBrief[section.field]}
            generatedItems={generatedBrief[section.field]}
            onChange={(items) => updateList(section.field, items)}
            onReset={() => resetList(section.field)}
          />
        ))}
      </div>
      <p className="mt-6 border-l-4 border-ink bg-cream px-4 py-3 text-sm leading-6 text-ink/70">
        Confirmed labels and evidence refer to the generated analysis. Editing the text does not
        re-verify your changes; user-added entries are marked and remain unverified.
      </p>
    </>
  )
}
