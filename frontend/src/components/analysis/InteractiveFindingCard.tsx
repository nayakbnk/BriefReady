import { CircleCheck, CircleHelp, Pencil, RotateCcw } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import type {
  AnalysisCategory,
  RequirementRelationship,
  TrackedRequirement,
} from '../../types'
import Badge from '../common/Badge'
import Button from '../common/Button'
import EvidenceQuote from '../common/EvidenceQuote'

const MAX_REQUIREMENT_EDIT_LENGTH = 2000

const categories: AnalysisCategory[] = [
  'functional',
  'non-functional',
  'content',
  'design',
  'integration',
  'security',
  'performance',
  'other',
]

type InteractiveFindingCardProps = {
  requirement: TrackedRequirement
  relationships: RequirementRelationship[]
  resolvedTargetIds: Set<string>
  canPersistWithBackend: boolean
  onSaveConfirmedEdit: (id: string, text: string, category: AnalysisCategory) => void
  onResolveUnclear: (payload: {
    id: string
    editedText: string
    category: AnalysisCategory
    answer: string
    promote: boolean
  }) => Promise<{ promoted: boolean; reason: string }>
  onReset: (id: string) => void
}

export default function InteractiveFindingCard({
  requirement,
  relationships,
  resolvedTargetIds,
  canPersistWithBackend,
  onSaveConfirmedEdit,
  onResolveUnclear,
  onReset,
}: InteractiveFindingCardProps) {
  const [isEditing, setIsEditing] = useState(false)
  const [draftText, setDraftText] = useState(requirement.currentText)
  const [draftCategory, setDraftCategory] = useState<AnalysisCategory>(
    requirement.currentCategory,
  )
  const [draftAnswer, setDraftAnswer] = useState(requirement.clarificationAnswer ?? '')
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const isConfirmed = requirement.currentClassification === 'confirmed'
  const isOriginalConfirmed = requirement.originalClassification === 'confirmed'

  const openEditor = () => {
    setDraftText(requirement.currentText)
    setDraftCategory(requirement.currentCategory)
    setDraftAnswer(requirement.clarificationAnswer ?? '')
    setErrorMessage(null)
    setIsEditing(true)
  }

  const handleCancel = () => {
    setIsEditing(false)
    setErrorMessage(null)
  }

  const handleSaveConfirmed = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const trimmed = draftText.trim()
    if (!trimmed) {
      setErrorMessage('Requirement description must not be empty.')
      return
    }
    if (trimmed.length > MAX_REQUIREMENT_EDIT_LENGTH) {
      setErrorMessage(
        `Requirement description must not exceed ${MAX_REQUIREMENT_EDIT_LENGTH.toLocaleString()} characters.`,
      )
      return
    }
    onSaveConfirmedEdit(requirement.id, trimmed, draftCategory)
    setIsEditing(false)
    setErrorMessage(null)
  }

  const handleUnclearSubmit = async (promote: boolean) => {
    const trimmedText = draftText.trim()
    if (!trimmedText) {
      setErrorMessage('Requirement description must not be empty.')
      return
    }
    if (trimmedText.length > MAX_REQUIREMENT_EDIT_LENGTH) {
      setErrorMessage(
        `Requirement description must not exceed ${MAX_REQUIREMENT_EDIT_LENGTH.toLocaleString()} characters.`,
      )
      return
    }
    if (promote && !draftAnswer.trim()) {
      setErrorMessage('Enter a client clarification answer before promoting.')
      return
    }

    setIsSubmitting(true)
    setErrorMessage(null)
    try {
      const outcome = await onResolveUnclear({
        id: requirement.id,
        editedText: trimmedText,
        category: draftCategory,
        answer: draftAnswer.trim(),
        promote,
      })
      if (promote && !outcome.promoted) {
        setErrorMessage(outcome.reason)
      } else {
        setIsEditing(false)
      }
    } catch (error) {
      setErrorMessage(
        error instanceof Error && error.message.trim()
          ? error.message
          : 'Could not evaluate the clarification answer. Try again.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <article className="grid gap-3 border-2 border-ink bg-white p-4 shadow-[3px_3px_0_0_#202020] sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={isConfirmed ? 'confirmed' : 'unclear'}>
            {isConfirmed ? (
              <CircleCheck size={13} aria-hidden="true" />
            ) : (
              <CircleHelp size={13} aria-hidden="true" />
            )}
            {requirement.id}
          </Badge>
          <Badge tone={isConfirmed ? 'confirmed' : 'unclear'}>
            {requirement.verificationStatus === 'source_verified'
              ? 'Source verified'
              : requirement.verificationStatus === 'clarified_by_user'
                ? 'Clarified by user'
                : 'Unresolved'}
          </Badge>
          <Badge tone="neutral">{requirement.currentCategory}</Badge>
          {requirement.userModified && <Badge tone="unverified">User edited</Badge>}
        </div>

        <div className="flex flex-wrap gap-2">
          {canPersistWithBackend && !isEditing && (
            <button
              type="button"
              onClick={openEditor}
              className="inline-flex items-center gap-1 border-2 border-ink bg-cream px-2.5 py-1 text-xs font-bold hover:bg-yellow"
              aria-label={
                isOriginalConfirmed
                  ? `Edit requirement ${requirement.id}`
                  : `Edit or resolve requirement ${requirement.id}`
              }
            >
              <Pencil size={12} aria-hidden="true" />
              {isOriginalConfirmed ? 'Edit' : 'Edit / Resolve'}
            </button>
          )}
          {requirement.userModified && (
            <button
              type="button"
              onClick={() => {
                setIsEditing(false)
                setErrorMessage(null)
                onReset(requirement.id)
              }}
              className="inline-flex items-center gap-1 border-2 border-ink bg-white px-2.5 py-1 text-xs font-bold hover:bg-cream"
              aria-label={`Reset requirement ${requirement.id}`}
            >
              <RotateCcw size={12} aria-hidden="true" />
              Reset
            </button>
          )}
        </div>
      </div>

      <div>
        <h3 className="text-base font-extrabold leading-6 sm:text-lg">
          {requirement.currentText}
        </h3>
        <p className="mt-1.5 text-sm leading-6 text-ink/75">{requirement.reason}</p>
        <p className="mt-1 text-xs font-semibold text-ink/60">
          Original classification: {requirement.originalClassification} · Current classification:{' '}
          {requirement.currentClassification}
        </p>
        {requirement.currentText !== requirement.originalText && (
          <p className="mt-2 border-l-2 border-ink/30 pl-3 text-xs leading-5 text-ink/70">
            <strong>Original AI finding:</strong> {requirement.originalText}
          </p>
        )}
        {requirement.clarificationAnswer && (
          <p className="mt-2 border-l-4 border-yellow bg-cream px-3 py-2 text-xs leading-5 text-ink">
            <strong>Client clarification answer:</strong> {requirement.clarificationAnswer}
          </p>
        )}
        {requirement.resolutionFeedback && !isEditing && (
          <p
            className="mt-2 text-xs font-semibold text-ink/75"
            role={requirement.verificationStatus === 'unresolved' ? 'alert' : 'status'}
          >
            {requirement.resolutionFeedback}
          </p>
        )}
      </div>

      {requirement.sourceQuote && (
        <EvidenceQuote quote={requirement.sourceQuote} label="Matched original text" />
      )}

      {requirement.modelEvidence &&
        requirement.modelEvidence !== requirement.sourceQuote && (
          <details className="border-2 border-ink/20 bg-cream p-3 text-sm">
            <summary className="cursor-pointer font-bold">
              AI-provided quotation (not the displayed source match)
            </summary>
            <p className="mt-2 italic leading-6">{requirement.modelEvidence}</p>
          </details>
        )}

      {relationships.length > 0 && (
        <div className="border-t-2 border-ink/15 pt-3">
          <p className="text-xs font-bold uppercase tracking-wide text-ink/60">
            Linked relationships
          </p>
          <ul className="mt-2 space-y-1.5 text-xs leading-5">
            {relationships.map((rel) => {
              const otherId =
                rel.sourceId === requirement.id ? rel.targetId : rel.sourceId
              const decisionResolved = resolvedTargetIds.has(rel.targetId)
              return (
                <li key={rel.id} className="border-l-2 border-ink/30 pl-2.5">
                  <span className="font-bold">
                    {rel.type.replace(/_/g, ' ')} → {otherId}
                  </span>{' '}
                  ({rel.certainty})
                  {decisionResolved && rel.type === 'blocked_by_unresolved'
                    ? ' — decision answered; uncertain link preserved'
                    : ''}
                  : {rel.description}
                </li>
              )
            })}
          </ul>
        </div>
      )}

      {isEditing && isOriginalConfirmed && (
        <form
          onSubmit={handleSaveConfirmed}
          className="grid gap-3 border-t-2 border-ink/20 bg-cream/60 p-3"
        >
          <label className="grid gap-1 text-xs font-bold">
            Requirement description
            <textarea
              aria-label={`Edit description for ${requirement.id}`}
              className="w-full border-2 border-ink bg-white px-3 py-2 text-sm font-normal"
              rows={2}
              value={draftText}
              onChange={(event) => setDraftText(event.target.value)}
            />
          </label>
          <label className="grid gap-1 text-xs font-bold">
            Category
            <select
              aria-label={`Edit category for ${requirement.id}`}
              className="border-2 border-ink bg-white px-3 py-2 text-sm font-normal"
              value={draftCategory}
              onChange={(event) =>
                setDraftCategory(event.target.value as AnalysisCategory)
              }
            >
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </label>
          {errorMessage && (
            <p className="text-xs font-bold text-red-800" role="alert">
              {errorMessage}
            </p>
          )}
          <div className="flex flex-wrap gap-2">
            <Button type="submit" className="min-h-9 px-3 py-1.5 text-xs">
              Save changes
            </Button>
            <Button
              type="button"
              variant="secondary"
              className="min-h-9 px-3 py-1.5 text-xs shadow-none"
              onClick={handleCancel}
            >
              Cancel
            </Button>
          </div>
        </form>
      )}

      {isEditing && !isOriginalConfirmed && (
        <form
          onSubmit={(event) => {
            event.preventDefault()
            void handleUnclearSubmit(true)
          }}
          className="grid gap-3 border-t-2 border-ink/20 bg-cream/60 p-3"
        >
          <label className="grid gap-1 text-xs font-bold">
            Requirement description
            <textarea
              aria-label={`Edit description for ${requirement.id}`}
              className="w-full border-2 border-ink bg-white px-3 py-2 text-sm font-normal"
              rows={2}
              value={draftText}
              onChange={(event) => setDraftText(event.target.value)}
              disabled={isSubmitting}
            />
          </label>
          <label className="grid gap-1 text-xs font-bold">
            Target category
            <select
              aria-label={`Edit category for ${requirement.id}`}
              className="border-2 border-ink bg-white px-3 py-2 text-sm font-normal"
              value={draftCategory}
              onChange={(event) =>
                setDraftCategory(event.target.value as AnalysisCategory)
              }
              disabled={isSubmitting}
            >
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </label>
          <label className="grid gap-1 text-xs font-bold">
            Client clarification answer
            <textarea
              aria-label={`Clarification answer for ${requirement.id}`}
              className="w-full border-2 border-ink bg-white px-3 py-2 text-sm font-normal"
              rows={2}
              value={draftAnswer}
              onChange={(event) => setDraftAnswer(event.target.value)}
              placeholder="Enter measurable client criteria to confirm this requirement..."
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
              {isSubmitting ? 'Checking…' : 'Verify & Promote'}
            </Button>
            <Button
              type="button"
              variant="secondary"
              className="min-h-9 px-3 py-1.5 text-xs shadow-none"
              onClick={() => void handleUnclearSubmit(false)}
              disabled={isSubmitting}
            >
              Save edit only
            </Button>
            <Button
              type="button"
              variant="quiet"
              className="min-h-9 px-3 py-1.5 text-xs"
              onClick={handleCancel}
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
