import { ArrowRight, CircleAlert, Eraser, Sparkles } from 'lucide-react'
import { useRef, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import Button from '../components/common/Button'
import LoadingState from '../components/common/LoadingState'
import PageHeader from '../components/common/PageHeader'
import Textarea from '../components/common/Textarea'
import { ApiRequestError, submitProjectRequest } from '../services/api'
import { useBriefSession } from '../contexts/BriefSessionContext'
import type { ProjectAnalysis } from '../types'
import {
  MAX_REQUEST_LENGTH,
  MIN_REQUEST_LENGTH,
  SAMPLE_REQUEST,
  getCharacterCount,
  getRequestValidationMessage,
} from '../utils/request'

type Feedback = {
  kind: 'success' | 'error'
  message: string
  analysis?: ProjectAnalysis
}

export default function AnalyzePage() {
  const navigate = useNavigate()
  const { beginAnalysisRequest, hasUnsavedEdits, setAnalysis } = useBriefSession()
  const [request, setRequest] = useState('')
  const [validationMessage, setValidationMessage] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<Feedback | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const submissionInProgress = useRef(false)

  const handleChange = (value: string) => {
    setRequest(value)
    setFeedback(null)
    if (validationMessage) {
      setValidationMessage(getRequestValidationMessage(value))
    }
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (submissionInProgress.current) {
      return
    }

    const message = getRequestValidationMessage(request)
    if (message) {
      setValidationMessage(message)
      setFeedback(null)
      return
    }

    if (
      hasUnsavedEdits &&
      !window.confirm(
        'Starting a new analysis will discard your unsaved brief, deliverables, and question edits. Continue?',
      )
    ) {
      return
    }

    submissionInProgress.current = true
    const requestId = beginAnalysisRequest()
    setIsSubmitting(true)
    setValidationMessage(null)
    setFeedback(null)

    try {
      const response = await submitProjectRequest(request)
      if (!setAnalysis(request, response.data, requestId)) {
        return
      }
      setFeedback({
        kind: 'success',
        message: response.message,
        analysis: response.data,
      })
    } catch (error) {
      const errorMessage =
        error instanceof ApiRequestError
          ? error.message
          : 'BriefReady could not reach the server. Check your connection and try again.'
      setFeedback({ kind: 'error', message: errorMessage })
    } finally {
      submissionInProgress.current = false
      setIsSubmitting(false)
    }
  }

  const handleClear = () => {
    setRequest('')
    setValidationMessage(null)
    setFeedback(null)
  }

  const handleSample = () => {
    setRequest(SAMPLE_REQUEST)
    setValidationMessage(null)
    setFeedback(null)
  }

  const characterCount = getCharacterCount(request)
  const overLimit = characterCount > MAX_REQUEST_LENGTH

  return (
    <>
      <PageHeader
        eyebrow="New analysis"
        title="Start with the client’s own words."
        description="Paste an early project request as received. Keep its original wording; it will be sent exactly as entered for analysis."
      />

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <form
          onSubmit={handleSubmit}
          aria-busy={isSubmitting}
          className="border-2 border-ink bg-white p-5 shadow-[4px_4px_0_0_#202020] sm:p-7"
          noValidate
        >
          <Textarea
            label="Client project request"
            name="project-request"
            value={request}
            onChange={(event) => handleChange(event.target.value)}
            placeholder={SAMPLE_REQUEST}
            error={
              validationMessage ??
              (overLimit
                ? `Keep the request under ${MAX_REQUEST_LENGTH.toLocaleString()} characters.`
                : undefined)
            }
            hint="Include the message as written. Do not add information that did not come from the client."
            disabled={isSubmitting}
            required
          />
          <div className="mt-2 flex flex-wrap items-center justify-between gap-3 text-xs">
            <span className={`font-semibold ${overLimit ? 'text-red-800' : 'text-ink/55'}`}>
              {characterCount.toLocaleString()} / {MAX_REQUEST_LENGTH.toLocaleString()} characters
            </span>
            <span className="text-ink/50">Minimum {MIN_REQUEST_LENGTH} characters</span>
          </div>

          <div className="mt-6 flex flex-col-reverse gap-3 border-t-2 border-ink/15 pt-5 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="secondary"
                onClick={handleSample}
                disabled={isSubmitting}
              >
                <Sparkles size={16} aria-hidden="true" />
                Use sample request
              </Button>
              <Button
                type="button"
                variant="quiet"
                onClick={handleClear}
                disabled={isSubmitting}
              >
                <Eraser size={16} aria-hidden="true" />
                Clear
              </Button>
            </div>
            <Button type="submit" disabled={overLimit || isSubmitting}>
              {isSubmitting ? 'Sending request…' : 'Analyse request'}
              {!isSubmitting && <ArrowRight size={17} aria-hidden="true" />}
            </Button>
          </div>

          {isSubmitting && (
            <div className="mt-5">
              <LoadingState label="Analysing the project request…" />
            </div>
          )}

          {feedback && (
            <div
              className={`mt-5 flex gap-3 border-2 border-ink p-4 text-sm leading-6 ${
                feedback.kind === 'success' ? 'bg-confirmed/50' : 'bg-unclear/60'
              }`}
              role={feedback.kind === 'success' ? 'status' : 'alert'}
            >
              <CircleAlert size={19} className="mt-0.5 shrink-0" aria-hidden="true" />
              <div>
                <p>{feedback.message}</p>
                {feedback.kind === 'success' && feedback.analysis && (
                  <Button
                    className="mt-3"
                    type="button"
                    variant="secondary"
                    onClick={() =>
                      navigate('/results', {
                        state: { analysis: feedback.analysis },
                      })
                    }
                  >
                    Review analysis
                    <ArrowRight size={16} aria-hidden="true" />
                  </Button>
                )}
              </div>
            </div>
          )}
        </form>

        <aside className="h-fit border-2 border-ink bg-cream p-5">
          <h2 className="text-lg font-black">Before you continue</h2>
          <ul className="mt-4 space-y-3 text-sm leading-6 text-ink/70">
            <li className="border-l-2 border-ink pl-3">Keep the original request intact.</li>
            <li className="border-l-2 border-ink pl-3">Remove private information you do not need to include.</li>
            <li className="border-l-2 border-ink pl-3">The sample is example input, not analysis output.</li>
          </ul>
          <p className="mt-5 border-t-2 border-ink/15 pt-4 text-xs leading-5 text-ink/55">
            Analysis is returned for this session only. BriefReady does not save project details.
          </p>
        </aside>
      </div>
    </>
  )
}
