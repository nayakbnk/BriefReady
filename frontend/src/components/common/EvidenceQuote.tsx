import { Quote } from 'lucide-react'

type EvidenceQuoteProps = {
  quote: string
  label?: string
}

export default function EvidenceQuote({
  quote,
  label = 'Evidence from the request',
}: EvidenceQuoteProps) {
  return (
    <figure className="border-l-4 border-ink bg-cream px-4 py-3">
      <figcaption className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-ink/60">
        <Quote size={14} aria-hidden="true" />
        {label}
      </figcaption>
      <blockquote className="text-sm italic leading-6">“{quote}”</blockquote>
    </figure>
  )
}
