import type { LucideIcon } from 'lucide-react'

type FeatureCardProps = {
  icon: LucideIcon
  title: string
  description: string
  number?: string
}

export default function FeatureCard({
  icon: Icon,
  title,
  description,
  number,
}: FeatureCardProps) {
  return (
    <article className="flex h-full flex-col border-2 border-ink bg-white p-5 shadow-[4px_4px_0_0_#202020] sm:p-6">
      <div className="mb-5 flex items-center justify-between">
        <span className="grid h-12 w-12 place-items-center border-2 border-ink bg-yellow">
          <Icon size={22} strokeWidth={2.25} aria-hidden="true" />
        </span>
        {number && (
          <span className="text-xs font-black uppercase tracking-widest text-ink/45">
            {number}
          </span>
        )}
      </div>
      <h3 className="text-lg font-extrabold">{title}</h3>
      <p className="mt-2 leading-6 text-ink/70">{description}</p>
    </article>
  )
}
