import { Clipboard, ListChecks, Plus, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import Badge from '../components/common/Badge'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import LoadingState from '../components/common/LoadingState'
import PageHeader from '../components/common/PageHeader'
import { useBriefSession } from '../contexts/BriefSessionContext'
import { requestDeliverables } from '../services/analysisArtifactsApi'
import type { DeliverableChecklistItem } from '../types'

let nextUserDeliverableId = 0

function checklistText(items: DeliverableChecklistItem[]): string {
  if (!items.length) return 'No checklist items.'
  return items
    .map((item) => {
      const lines = [
        `${item.status === 'completed' ? '[x]' : '[ ]'} ${item.title}`,
        `Source: ${item.source === 'generated' ? `verified requirement ${item.sourceRequirementId}` : 'user-added, unconfirmed'}`,
      ]
      if (item.description) lines.push(`Description: ${item.description}`)
      if (item.evidence) lines.push(`Evidence: “${item.evidence}”`)
      return lines.join('\n')
    })
    .join('\n\n')
}

export default function DeliverablesPage() {
  const {
    projectDescription,
    analysis,
    generatedDeliverables,
    editedDeliverables,
    activeResolutions,
    setGeneratedDeliverables,
    setEditedDeliverables,
  } = useBriefSession()
  const [isLoading, setIsLoading] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [copyMessage, setCopyMessage] = useState<string | null>(null)
  const [addTitle, setAddTitle] = useState('')
  const [addDescription, setAddDescription] = useState('')
  const [addError, setAddError] = useState<string | null>(null)
  const [retryCount, setRetryCount] = useState(0)
  const requests = useRef(new Map<string, Promise<DeliverableChecklistItem[]>>())
  const generationKey =
    projectDescription && analysis
      ? `${projectDescription}\u0000${JSON.stringify(analysis)}\u0000${JSON.stringify(activeResolutions ?? null)}`
      : null

  useEffect(() => {
    if (!projectDescription || !analysis || generatedDeliverables || !generationKey) return

    let active = true
    setIsLoading(true)
    setLoadError(null)
    let pending = requests.current.get(generationKey)
    if (!pending) {
      pending = requestDeliverables(
        projectDescription,
        analysis,
        activeResolutions,
      ).then((response) =>
        response.data.deliverables.map((item) => ({ ...item })),
      )
      requests.current.set(generationKey, pending)
    }

    pending.then(
      (items) => {
        if (active) {
          setGeneratedDeliverables(items)
          setIsLoading(false)
        }
      },
      (error: unknown) => {
        if (active) {
          requests.current.delete(generationKey)
          setLoadError(
            error instanceof Error && error.message.trim()
              ? error.message
              : 'BriefReady could not load deliverables. Check your connection and try again.',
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
    generatedDeliverables,
    generationKey,
    projectDescription,
    retryCount,
    setGeneratedDeliverables,
  ])

  const addUserItem = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const title = addTitle.trim()
    if (!title) {
      setAddError('Enter a title for the checklist item.')
      return
    }
    nextUserDeliverableId += 1
    const item: DeliverableChecklistItem = {
      id: `USER-DEL-${nextUserDeliverableId}`,
      title,
      description: addDescription.trim(),
      sourceRequirementId: null,
      evidence: null,
      status: 'pending',
      source: 'user',
    }
    setEditedDeliverables([...(editedDeliverables ?? []), item])
    setAddTitle('')
    setAddDescription('')
    setAddError(null)
  }

  const handleCopy = async () => {
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard access is unavailable.')
      await navigator.clipboard.writeText(checklistText(editedDeliverables ?? []))
      setCopyMessage('Checklist copied to clipboard.')
    } catch {
      setCopyMessage('Could not access the clipboard. Select and copy the checklist manually.')
    }
  }

  const updateItem = (
    itemId: string,
    update: Partial<DeliverableChecklistItem>,
  ) => {
    setEditedDeliverables(
      (editedDeliverables ?? []).map((item) =>
        item.id === itemId && item.source === 'user' ? { ...item, ...update } : item,
      ),
    )
  }

  const removeUserItem = (itemId: string) => {
    setEditedDeliverables(
      (editedDeliverables ?? []).filter(
        (item) => item.id !== itemId || item.source !== 'user',
      ),
    )
  }

  if (!analysis || !projectDescription) {
    return (
      <>
        <PageHeader
          eyebrow="Deliverables"
          title="Track verified project scope."
          description="Checklist entries are generated only from requirements re-verified against the original request."
        />
        <EmptyState
          icon={ListChecks}
          title="No analysis available"
          description="Analyse a client request first. User-created checklist items remain separate from confirmed project scope."
          action={<Button to="/analyze">Analyse a request</Button>}
        />
      </>
    )
  }

  if (!generatedDeliverables || !editedDeliverables) {
    return (
      <>
        <PageHeader
          eyebrow="Deliverables"
          title="Preparing your checklist."
          description="Potential deliverables and unverified findings are not converted into confirmed checklist items."
        />
        {isLoading && <LoadingState label="Generating a checklist from verified requirements…" />}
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

  const total = editedDeliverables.length
  const completed = editedDeliverables.filter((item) => item.status === 'completed').length
  const remaining = total - completed
  const progress = total ? Math.round((completed / total) * 100) : 0

  return (
    <>
      <PageHeader
        eyebrow="Deliverables"
        title="Track verified project scope."
        description="Generated items map directly to confirmed requirements. User-added items are not presented as client-confirmed."
        action={
          <Button onClick={handleCopy}>
            <Clipboard size={16} aria-hidden="true" />
            Copy checklist
          </Button>
        }
      />

      <section className="border-2 border-ink bg-white p-5 shadow-[3px_3px_0_0_#202020] sm:p-7">
        <div className="grid gap-4 sm:grid-cols-3">
          {[
            ['Total items', total],
            ['Completed', completed],
            ['Remaining', remaining],
          ].map(([label, count]) => (
            <div key={label} className="border-2 border-ink bg-cream p-4">
              <p className="text-xs font-extrabold uppercase tracking-wide text-ink/60">{label}</p>
              <p className="mt-1 text-2xl font-black">{count}</p>
            </div>
          ))}
        </div>
        <div className="mt-5 flex items-center justify-between gap-3 text-sm font-bold">
          <span>Checklist progress</span>
          <span>{progress}%</span>
        </div>
        <div
          className="mt-2 h-4 border-2 border-ink bg-cream"
          role="progressbar"
          aria-label="Deliverables checklist progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress}
        >
          <div
            className="h-full bg-confirmed transition-[width]"
            style={{ width: `${progress}%` }}
          />
        </div>
      </section>

      {generatedDeliverables.length === 0 && (
        <div className="mt-5">
          <EmptyState
            compact
            icon={ListChecks}
            title="No confirmed deliverables"
            description="No checklist items were generated because the verified analysis contains no supported confirmed requirements. Potential and unverified findings are excluded."
          />
        </div>
      )}

      {copyMessage && (
        <p className="mt-4 text-sm font-bold" role="status">{copyMessage}</p>
      )}

      <section className="mt-6 grid gap-4">
        {editedDeliverables.map((item) => {
          const generated = item.source === 'generated'
          return (
            <article
              key={item.id}
              className={`border-2 border-ink p-4 shadow-[2px_2px_0_0_#202020] sm:p-5 ${
                item.status === 'completed' ? 'bg-confirmed/35' : 'bg-white'
              }`}
            >
              <div className="flex items-start gap-3">
                <input
                  type="checkbox"
                  className="mt-1 h-5 w-5 accent-[#202020]"
                  checked={item.status === 'completed'}
                  onChange={(event) =>
                    setEditedDeliverables(
                      editedDeliverables.map((current) =>
                        current.id === item.id
                          ? { ...current, status: event.target.checked ? 'completed' : 'pending' }
                          : current,
                      ),
                    )
                  }
                  aria-label={`Mark ${item.title} complete`}
                />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    {generated ? (
                      <h2 className={`text-lg font-black ${item.status === 'completed' ? 'line-through' : ''}`}>
                        {item.title}
                      </h2>
                    ) : (
                      <input
                        className="min-w-0 flex-1 border-2 border-ink bg-cream px-2 py-1 text-lg font-black"
                        aria-label={`Edit user-added item ${item.id}`}
                        value={item.title}
                        onChange={(event) => updateItem(item.id, { title: event.target.value })}
                      />
                    )}
                    <Badge tone={item.status === 'completed' ? 'confirmed' : 'neutral'}>
                      {item.status === 'completed' ? 'Completed' : 'Pending'}
                    </Badge>
                    <Badge tone={generated ? 'confirmed' : 'missing'}>
                      {generated ? 'Verified requirement' : 'User-added · unconfirmed'}
                    </Badge>
                  </div>
                  {item.description &&
                    (generated ? (
                      <p className="mt-2 text-sm leading-6 text-ink/70">{item.description}</p>
                    ) : (
                      <textarea
                        className="mt-3 w-full border-2 border-ink bg-cream px-3 py-2 text-sm leading-6"
                        aria-label={`Edit description for ${item.title}`}
                        value={item.description}
                        rows={2}
                        onChange={(event) =>
                          updateItem(item.id, { description: event.target.value })
                        }
                      />
                    ))}
                  {!generated && !item.description && (
                    <textarea
                      className="mt-3 w-full border-2 border-ink bg-cream px-3 py-2 text-sm leading-6"
                      aria-label={`Edit description for ${item.title}`}
                      value={item.description}
                      placeholder="Optional description"
                      rows={2}
                      onChange={(event) =>
                        updateItem(item.id, { description: event.target.value })
                      }
                    />
                  )}
                  {generated && (
                    <p className="mt-2 text-xs font-semibold text-ink/60">
                      Source requirement: {item.sourceRequirementId}
                    </p>
                  )}
                  {item.evidence && (
                    <blockquote className="mt-3 border-l-4 border-confirmed bg-cream px-3 py-2 text-sm italic leading-6">
                      “{item.evidence}”
                      <span className="mt-1 block text-xs not-italic text-ink/55">
                        Supporting evidence from the original request
                      </span>
                    </blockquote>
                  )}
                </div>
                {!generated && (
                  <button
                    type="button"
                    className="inline-flex items-center gap-1 border-2 border-ink bg-white px-2 py-1 text-xs font-bold"
                    onClick={() => removeUserItem(item.id)}
                    aria-label={`Remove user-added item ${item.id}`}
                  >
                    <Trash2 size={14} aria-hidden="true" />
                    Remove
                  </button>
                )}
              </div>
            </article>
          )
        })}
      </section>

      <form
        onSubmit={addUserItem}
        className="mt-6 border-2 border-ink bg-cream p-5"
      >
        <h2 className="text-lg font-black">Add a personal checklist item</h2>
        <p className="mt-1 text-sm leading-6 text-ink/65">
          User-added items are private to this session and are not confirmed project requirements.
        </p>
        <div className="mt-4 grid gap-3">
          <label className="grid gap-1 text-sm font-bold">
            Item title
            <input
              className="border-2 border-ink bg-white px-3 py-2 font-normal"
              value={addTitle}
              onChange={(event) => setAddTitle(event.target.value)}
              aria-invalid={Boolean(addError)}
            />
          </label>
          <label className="grid gap-1 text-sm font-bold">
            Description (optional)
            <textarea
              className="border-2 border-ink bg-white px-3 py-2 font-normal"
              value={addDescription}
              onChange={(event) => setAddDescription(event.target.value)}
              rows={2}
            />
          </label>
          {addError && <p className="text-sm font-bold text-red-800" role="alert">{addError}</p>}
          <div>
            <Button type="submit">
              <Plus size={16} aria-hidden="true" />
              Add user item
            </Button>
          </div>
        </div>
      </form>

      <p className="mt-5 text-xs leading-5 text-ink/55">
        Generated checklist state and user-added edits remain in this session only.{' '}
        <Link className="font-bold underline" to="/results">Review verified analysis</Link>.
      </p>
    </>
  )
}
