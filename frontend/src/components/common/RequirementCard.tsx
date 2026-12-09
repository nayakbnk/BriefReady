import { CircleCheck, CircleHelp, CircleMinus } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import type { Requirement } from '../../types'
import Badge from './Badge'
import EvidenceQuote from './EvidenceQuote'

const categoryDetails: Record<
  Requirement['category'],
  { label: string; icon: LucideIcon; tone: Requirement['category'] }
> = {
  confirmed: { label: 'Confirmed', icon: CircleCheck, tone: 'confirmed' },
  unclear: { label: 'Unclear', icon: CircleHelp, tone: 'unclear' },
  missing: { label: 'Missing', icon: CircleMinus, tone: 'missing' },
}

type RequirementCardProps = {
  requirement: Requirement
}

export default function RequirementCard({ requirement }: RequirementCardProps) {
  const category = categoryDetails[requirement.category]
  const Icon = category.icon

  return (
    <article className="grid gap-4 border-2 border-ink bg-white p-5 shadow-[3px_3px_0_0_#202020]">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Badge tone={category.tone}>
          <Icon size={14} aria-hidden="true" />
          {category.label}
        </Badge>
      </div>
      <div>
        <h3 className="text-lg font-extrabold">{requirement.title}</h3>
        <p className="mt-2 leading-6 text-ink/75">{requirement.detail}</p>
      </div>
      {requirement.evidence && (
        <EvidenceQuote quote={requirement.evidence} label={requirement.evidenceLabel} />
      )}
      {requirement.modelEvidence && requirement.modelEvidence !== requirement.evidence && (
        <details className="border-2 border-ink/20 bg-cream p-3 text-sm">
          <summary className="cursor-pointer font-bold">
            AI-provided quotation (not the displayed source match)
          </summary>
          <p className="mt-2 italic leading-6">{requirement.modelEvidence}</p>
        </details>
      )}
    </article>
  )
}
