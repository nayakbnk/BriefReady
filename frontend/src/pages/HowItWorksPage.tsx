import {
  ClipboardList,
  FileCheck2,
  FileInput,
  MessageSquareText,
  ScanText,
} from 'lucide-react'
import Button from '../components/common/Button'
import EvidenceQuote from '../components/common/EvidenceQuote'
import PageHeader from '../components/common/PageHeader'
import SectionHeader from '../components/common/SectionHeader'

const workflow = [
  {
    step: '01',
    title: 'Start with the original words',
    description: 'Bring in the client’s informal request as it was received. Keeping the source intact helps preserve context.',
    icon: FileInput,
  },
  {
    step: '02',
    title: 'Identify what the request actually says',
    description: 'Separate explicit statements from vague wording, assumptions, and details the client has not supplied.',
    icon: ScanText,
  },
  {
    step: '03',
    title: 'Review evidence and open questions',
    description: 'Check the source quotation for each finding. Decide whether it is confirmed, unclear, or still missing.',
    icon: MessageSquareText,
  },
  {
    step: '04',
    title: 'Organise the working brief',
    description: 'Bring reviewed requirements, deliverables, constraints, responsibilities, and acceptance criteria together.',
    icon: ClipboardList,
  },
  {
    step: '05',
    title: 'Agree on next steps',
    description: 'Use prioritised clarification questions to guide a conversation before treating open items as commitments.',
    icon: FileCheck2,
  },
]

export default function HowItWorksPage() {
  return (
    <div className="mx-auto max-w-7xl px-5 py-14 sm:px-8 sm:py-20">
      <PageHeader
        eyebrow="How it works"
        title="A careful path from a request to a shared understanding."
        description="The goal is not to guess what a client meant. It is to make the knowns, unknowns, and evidence easier to review together."
        action={<Button to="/analyze">Explore the workspace</Button>}
      />

      <div className="grid gap-12 lg:grid-cols-[1.2fr_0.8fr]">
        <ol className="space-y-4">
          {workflow.map(({ step, title, description, icon: Icon }) => (
            <li
              key={step}
              className="grid gap-4 border-2 border-ink bg-white p-5 shadow-[3px_3px_0_0_#202020] sm:grid-cols-[3.5rem_1fr] sm:p-6"
            >
              <span className="grid h-12 w-12 place-items-center border-2 border-ink bg-yellow">
                <Icon size={21} aria-hidden="true" />
              </span>
              <div>
                <p className="text-xs font-extrabold uppercase tracking-[0.15em] text-ink/50">
                  Step {step}
                </p>
                <h2 className="mt-1 text-lg font-black">{title}</h2>
                <p className="mt-2 leading-6 text-ink/70">{description}</p>
              </div>
            </li>
          ))}
        </ol>
        <aside className="h-fit border-2 border-ink bg-yellow/35 p-5 sm:p-6">
          <SectionHeader
            eyebrow="Why evidence matters"
            title="Keep interpretation reviewable."
            description="A quotation helps people see what wording supports a finding. It is a starting point for review, not proof that the interpretation is correct."
          />
          <div className="mt-5">
            <EvidenceQuote
              label="Illustrative quotation format"
              quote="[A source quotation will be shown here after a real request is analysed.]"
            />
          </div>
          <p className="mt-4 text-xs leading-5 text-ink/60">
            The bracketed text above is an explanation of the interface, not client evidence.
          </p>
        </aside>
      </div>

      <section className="mt-16 border-t-2 border-ink/15 pt-12">
        <SectionHeader
          eyebrow="Three distinct outcomes"
          title="Different kinds of uncertainty deserve different treatment."
          description="Keeping these categories separate helps teams avoid presenting missing details as though they were agreed."
        />
        <div className="mt-8 grid gap-4 md:grid-cols-3">
          {[
            {
              title: 'Confirmed',
              copy: 'Explicitly supported by the client’s words. Keep the evidence available for review.',
              tone: 'bg-confirmed',
            },
            {
              title: 'Unclear',
              copy: 'Mentioned, but not precise enough to settle what is expected. Ask what the client means.',
              tone: 'bg-unclear',
            },
            {
              title: 'Missing',
              copy: 'Not provided in the request. Record it as unknown; do not fill it in by assumption.',
              tone: 'bg-missing',
            },
          ].map(({ title, copy, tone }) => (
            <article key={title} className={`border-2 border-ink p-5 ${tone}`}>
              <h3 className="text-xl font-black">{title}</h3>
              <p className="mt-2 leading-6">{copy}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  )
}
