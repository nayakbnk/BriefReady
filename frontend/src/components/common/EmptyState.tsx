import type { LucideIcon } from 'lucide-react'
import { Inbox } from 'lucide-react'
import type { ReactNode } from 'react'

type EmptyStateProps = {
  title: string
  description: string
  icon?: LucideIcon
  action?: ReactNode
  compact?: boolean
}

export default function EmptyState({
  title,
  description,
  icon: Icon = Inbox,
  action,
  compact = false,
}: EmptyStateProps) {
  return (
    <div
      className={`flex flex-col items-start border-2 border-dashed border-ink/35 bg-white/70 ${
        compact ? 'gap-3 p-5' : 'gap-4 p-6 sm:p-8'
      }`}
    >
      <span className="grid h-11 w-11 place-items-center border-2 border-ink bg-cream">
        <Icon size={21} aria-hidden="true" />
      </span>
      <div>
        <h3 className="text-lg font-extrabold">{title}</h3>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-ink/70">{description}</p>
      </div>
      {action}
    </div>
  )
}
