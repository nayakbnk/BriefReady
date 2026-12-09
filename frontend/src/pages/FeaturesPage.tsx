import {
  ClipboardCheck,
  FilePenLine,
  FileSearch2,
  ListChecks,
  MessageCircleQuestion,
  Quote,
  TriangleAlert,
} from 'lucide-react'
import { ArrowRight } from 'lucide-react'
import Button from '../components/common/Button'
import FeatureCard from '../components/common/FeatureCard'
import PageHeader from '../components/common/PageHeader'

const features = [
  {
    title: 'Requirement extraction',
    description: 'Organise the client’s stated needs into a readable structure without adding unsupported assumptions.',
    icon: FileSearch2,
  },
  {
    title: 'Evidence-backed classification',
    description: 'Keep the original wording near each finding so people can review how it was interpreted.',
    icon: Quote,
  },
  {
    title: 'Missing information detection',
    description: 'Highlight areas the request does not address so they can be discussed instead of guessed.',
    icon: ClipboardCheck,
  },
  {
    title: 'Contradiction identification',
    description: 'Bring conflicting statements into view for follow-up before they become delivery surprises.',
    icon: TriangleAlert,
  },
  {
    title: 'Editable project brief',
    description: 'Shape the reviewed findings into a working brief that teams can refine with the client.',
    icon: FilePenLine,
  },
  {
    title: 'Deliverables checklist',
    description: 'Turn confirmed outputs into a practical checklist without treating possibilities as commitments.',
    icon: ListChecks,
  },
  {
    title: 'Prioritised clarification questions',
    description: 'Focus the next conversation on open questions, with priority cues to help guide discussion.',
    icon: MessageCircleQuestion,
  },
]

export default function FeaturesPage() {
  return (
    <div className="mx-auto max-w-7xl px-5 py-14 sm:px-8 sm:py-20">
      <PageHeader
        eyebrow="Features"
        title="A more grounded way to shape project scope."
        description="BriefReady is designed to keep source evidence, open questions, and project planning connected from the first request."
        action={
          <Button to="/analyze">
            Explore the workspace
            <ArrowRight size={17} aria-hidden="true" />
          </Button>
        }
      />
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {features.map((feature, index) => (
          <FeatureCard
            key={feature.title}
            {...feature}
            number={String(index + 1).padStart(2, '0')}
          />
        ))}
      </div>
      <p className="mt-8 border-l-4 border-yellow bg-white px-4 py-3 text-sm leading-6 text-ink/70">
        The workspace uses the configured backend for analysis and checks evidence against the
        original request. Evidence matching supports review; it does not prove that an interpretation
        is semantically correct.
      </p>
    </div>
  )
}
