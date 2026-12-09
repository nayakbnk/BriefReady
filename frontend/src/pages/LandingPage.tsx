import {
  ArrowDown,
  ArrowRight,
  CircleCheck,
  CircleHelp,
  CircleMinus,
  FileCheck2,
  FileSearch2,
  ListChecks,
  MessageSquareText,
  ScanText,
  ShieldCheck,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import Button from '../components/common/Button'
import FeatureCard from '../components/common/FeatureCard'
import SectionHeader from '../components/common/SectionHeader'

const workflowSteps = [
  {
    number: '01',
    title: 'Bring the original request',
    description: 'Start with the client’s message, notes, or early project description.',
    icon: FileSearch2,
  },
  {
    number: '02',
    title: 'Separate signal from uncertainty',
    description: 'See what is supported, what needs clarification, and what is still missing.',
    icon: ScanText,
  },
  {
    number: '03',
    title: 'Shape a clearer brief',
    description: 'Organise the findings into deliverables, constraints, and questions.',
    icon: FileCheck2,
  },
]

const highlights = [
  {
    title: 'Evidence stays in view',
    description: 'Keep source wording close to each requirement so decisions are easier to trace.',
    icon: ShieldCheck,
  },
  {
    title: 'Questions have a purpose',
    description: 'Focus conversations on the gaps and ambiguities that affect project scope.',
    icon: MessageSquareText,
  },
  {
    title: 'From notes to next steps',
    description: 'Bring requirements, deliverables, and responsibilities into one working brief.',
    icon: ListChecks,
  },
]

export default function LandingPage() {
  return (
    <>
      <section className="overflow-hidden border-b-2 border-ink bg-cream">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-5 py-16 sm:px-8 sm:py-24 lg:grid-cols-[1.1fr_0.9fr] lg:py-28">
          <div>
            <p className="mb-5 inline-flex items-center gap-2 border-2 border-ink bg-white px-3 py-2 text-xs font-extrabold uppercase tracking-[0.14em]">
              <span className="h-2.5 w-2.5 bg-yellow" />
              Better briefs start with better questions
            </p>
            <h1 className="max-w-3xl text-4xl font-black leading-[1.05] tracking-tight sm:text-6xl">
              Turn vague requests into <span className="underline decoration-yellow decoration-[7px] underline-offset-4">clear project briefs.</span>
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-ink/70">
              BriefReady helps teams make sense of early client requests, keep evidence close, and
              spot what still needs a conversation.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Button to="/analyze">
                Analyse a request
                <ArrowRight size={18} aria-hidden="true" />
              </Button>
              <Button to="/how-it-works" variant="secondary">
                See how it works
              </Button>
            </div>
            <p className="mt-4 text-xs leading-5 text-ink/55">
              No assumptions presented as facts. No hidden project history.
            </p>
          </div>
          <div className="relative mx-auto w-full max-w-lg">
            <div className="absolute -right-3 -top-3 h-full w-full border-2 border-ink bg-yellow" />
            <div className="relative border-2 border-ink bg-white p-5 shadow-[5px_5px_0_0_#202020] sm:p-7">
              <div className="flex items-start justify-between gap-4 border-b-2 border-ink/15 pb-4">
                <div>
                  <p className="text-xs font-extrabold uppercase tracking-[0.15em] text-ink/55">
                    A clearer starting point
                  </p>
                  <h2 className="mt-1 text-xl font-black">Request, organised</h2>
                </div>
                <span className="grid h-10 w-10 place-items-center border-2 border-ink bg-yellow">
                  <FileCheck2 size={20} aria-hidden="true" />
                </span>
              </div>
              <div className="mt-5 space-y-3">
                <div className="flex gap-3 border-2 border-ink bg-confirmed/60 p-3">
                  <CircleCheck size={19} className="mt-0.5 shrink-0" aria-hidden="true" />
                  <div>
                    <p className="font-bold">Confirmed</p>
                    <p className="mt-1 text-sm leading-5 text-ink/70">Supported by the request’s wording.</p>
                  </div>
                </div>
                <div className="flex gap-3 border-2 border-ink bg-unclear/60 p-3">
                  <CircleHelp size={19} className="mt-0.5 shrink-0" aria-hidden="true" />
                  <div>
                    <p className="font-bold">Unclear</p>
                    <p className="mt-1 text-sm leading-5 text-ink/70">Needs a more precise answer.</p>
                  </div>
                </div>
                <div className="flex gap-3 border-2 border-ink bg-missing p-3">
                  <CircleMinus size={19} className="mt-0.5 shrink-0" aria-hidden="true" />
                  <div>
                    <p className="font-bold">Missing</p>
                    <p className="mt-1 text-sm leading-5 text-ink/70">Not provided yet; don’t fill it in by guessing.</p>
                  </div>
                </div>
              </div>
              <p className="mt-4 text-xs leading-5 text-ink/55">
                This is a preview of the classification approach, not project analysis.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-5 py-16 sm:px-8 sm:py-20">
        <SectionHeader
          eyebrow="The challenge"
          title="A small ambiguity can become a big scope surprise."
          description="Early requests are often short on context. Teams still need to decide what was actually agreed, what is open to interpretation, and what nobody has discussed."
        />
        <div className="mt-9 grid gap-4 md:grid-cols-3">
          {[
            ['Unclear expectations', '“Make it easy to use” can mean very different things to different people.'],
            ['Unnoticed gaps', 'Important details like ownership, approval, or deadlines may be absent.'],
            ['Scope surprises', 'Assumptions made early can turn into rework and difficult conversations.'],
          ].map(([title, description], index) => (
            <article key={title} className="border-2 border-ink bg-white p-5">
              <span className="text-sm font-black text-ink/40">0{index + 1}</span>
              <h3 className="mt-3 text-lg font-extrabold">{title}</h3>
              <p className="mt-2 leading-6 text-ink/70">{description}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="border-y-2 border-ink bg-yellow/35">
        <div className="mx-auto grid max-w-7xl gap-10 px-5 py-16 sm:px-8 lg:grid-cols-[0.8fr_1.2fr] lg:py-20">
          <div>
            <p className="mb-3 text-xs font-extrabold uppercase tracking-[0.18em]">The BriefReady approach</p>
            <h2 className="text-3xl font-black leading-tight sm:text-4xl">
              Make the next conversation more useful.
            </h2>
            <p className="mt-4 leading-7 text-ink/70">
              Organise what the client said without turning uncertainty into certainty. Keep
              evidence visible and make open questions part of the brief.
            </p>
            <Link to="/features" className="mt-6 inline-flex items-center gap-2 font-extrabold underline underline-offset-4">
              Explore the features
              <ArrowRight size={17} aria-hidden="true" />
            </Link>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            {[
              { label: 'Confirmed', text: 'What the request supports', icon: CircleCheck, style: 'bg-confirmed' },
              { label: 'Unclear', text: 'What needs clarification', icon: CircleHelp, style: 'bg-unclear' },
              { label: 'Missing', text: 'What has not been provided', icon: CircleMinus, style: 'bg-missing' },
            ].map(({ label, text, icon: Icon, style }) => (
              <div key={label} className={`border-2 border-ink p-4 shadow-[3px_3px_0_0_#202020] ${style}`}>
                <Icon size={22} aria-hidden="true" />
                <h3 className="mt-6 font-black">{label}</h3>
                <p className="mt-1 text-sm leading-5">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-5 py-16 sm:px-8 sm:py-20">
        <SectionHeader
          eyebrow="A simple workflow"
          title="From raw request to ready-to-discuss brief."
          description="A clear sequence keeps the original client message at the centre of the process."
          action={
            <Button to="/how-it-works" variant="secondary">
              Full workflow
              <ArrowRight size={16} aria-hidden="true" />
            </Button>
          }
        />
        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {workflowSteps.map(({ number, title, description, icon }) => (
            <FeatureCard
              key={number}
              number={number}
              title={title}
              description={description}
              icon={icon}
            />
          ))}
        </div>
      </section>

      <section className="border-y-2 border-ink bg-white">
        <div className="mx-auto max-w-7xl px-5 py-16 sm:px-8 sm:py-20">
          <SectionHeader
            eyebrow="Built for clarity"
            title="Keep the important details connected."
            description="A structured workspace designed around the questions teams need to answer before work begins."
          />
          <div className="mt-9 grid gap-5 md:grid-cols-3">
            {highlights.map((feature) => (
              <FeatureCard key={feature.title} {...feature} />
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto w-full max-w-7xl px-5 py-16 sm:px-8 sm:py-20">
        <div className="flex flex-col items-start gap-6 border-2 border-ink bg-yellow p-6 shadow-[5px_5px_0_0_#202020] sm:flex-row sm:items-center sm:justify-between sm:p-9">
          <div className="max-w-2xl">
            <p className="text-xs font-extrabold uppercase tracking-[0.18em]">Start with the request</p>
            <h2 className="mt-2 text-3xl font-black">Make room for clarity before kickoff.</h2>
            <p className="mt-3 leading-6 text-ink/75">
              Submit a real request to the configured backend. Analysis and edits remain in the
              current in-memory session and are not saved to project history.
            </p>
          </div>
          <Button to="/analyze" variant="secondary" className="shrink-0">
            Open the workspace
            <ArrowDown size={17} aria-hidden="true" />
          </Button>
        </div>
      </section>
    </>
  )
}
