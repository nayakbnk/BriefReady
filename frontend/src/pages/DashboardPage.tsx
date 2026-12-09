import {
  ArrowRight,
  CircleAlert,
  CircleCheck,
  CircleHelp,
  FilePlus2,
  ListChecks,
  RefreshCw,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import Button from '../components/common/Button'
import EmptyState from '../components/common/EmptyState'
import PageHeader from '../components/common/PageHeader'
import { checkBackendHealth } from '../services/api'

export default function DashboardPage() {
  const [healthCheckVersion, setHealthCheckVersion] = useState(0)
  const [health, setHealth] = useState<
    | { status: 'checking' }
    | { status: 'connected' }
    | { status: 'error'; message: string }
  >({ status: 'checking' })

  useEffect(() => {
    let isCurrent = true
    setHealth({ status: 'checking' })

    checkBackendHealth()
      .then(() => {
        if (isCurrent) {
          setHealth({ status: 'connected' })
        }
      })
      .catch((error: unknown) => {
        if (isCurrent) {
          setHealth({
            status: 'error',
            message:
              error instanceof Error
                ? error.message
                : 'The backend health check failed. Please try again.',
          })
        }
      })

    return () => {
      isCurrent = false
    }
  }, [healthCheckVersion])

  return (
    <>
      <PageHeader
        eyebrow="Your workspace"
        title="Make the next project conversation clearer."
        description="Start with the client’s request, review what is known, and make space for the questions that remain."
        action={
          <Button to="/analyze">
            Analyse a request
            <ArrowRight size={17} aria-hidden="true" />
          </Button>
        }
      />

      <section
        role={health.status === 'error' ? 'alert' : 'status'}
        aria-live={health.status === 'error' ? 'assertive' : 'polite'}
        className={`mb-7 flex flex-wrap items-center justify-between gap-3 border-2 border-ink p-4 text-sm ${
          health.status === 'connected'
            ? 'bg-confirmed/60'
            : health.status === 'error'
              ? 'bg-unclear/60'
              : 'bg-white'
        }`}
      >
        <div className="flex items-start gap-3">
          {health.status === 'connected' ? (
            <CircleCheck size={19} aria-hidden="true" />
          ) : (
            <CircleAlert size={19} aria-hidden="true" />
          )}
          <div>
            <p className="font-bold">
              {health.status === 'checking'
                ? 'Checking backend availability…'
                : health.status === 'connected'
                  ? 'Backend connected.'
                  : 'Backend health check failed.'}
            </p>
            {health.status === 'error' && (
              <p className="mt-1 leading-5 text-ink/70">{health.message}</p>
            )}
          </div>
        </div>
        {health.status === 'error' && (
          <Button
            variant="secondary"
            onClick={() => setHealthCheckVersion((version) => version + 1)}
          >
            <RefreshCw size={16} aria-hidden="true" />
            Retry backend check
          </Button>
        )}
      </section>

      <section className="grid gap-4 md:grid-cols-3" aria-label="Workflow overview">
        {[
          { number: '01', title: 'Add a request', text: 'Bring in the client’s original wording.', icon: FilePlus2 },
          { number: '02', title: 'Review the details', text: 'Separate confirmed, unclear, and missing.', icon: CircleHelp },
          { number: '03', title: 'Prepare next steps', text: 'Shape a brief and useful questions.', icon: ListChecks },
        ].map(({ number, title, text, icon: Icon }) => (
          <article key={number} className="border-2 border-ink bg-white p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-black tracking-widest text-ink/45">{number}</span>
              <Icon size={20} aria-hidden="true" />
            </div>
            <h2 className="mt-5 font-extrabold">{title}</h2>
            <p className="mt-2 text-sm leading-6 text-ink/65">{text}</p>
          </article>
        ))}
      </section>

      <section className="mt-10">
        <div className="mb-4 flex items-end justify-between gap-4">
          <div>
            <p className="text-xs font-extrabold uppercase tracking-[0.16em] text-ink/55">
              Recent activity
            </p>
            <h2 className="mt-1 text-2xl font-black">Project history</h2>
          </div>
          <span className="border-2 border-ink bg-missing px-2.5 py-1 text-xs font-bold">
            Not available in this phase
          </span>
        </div>
        <EmptyState
          title="No project activity to show"
          description="BriefReady does not save project history. Submitted requests are sent to the configured backend for analysis; results remain in the current in-memory session."
          icon={ListChecks}
          action={<Button to="/analyze">Start with a request</Button>}
        />
      </section>
    </>
  )
}
