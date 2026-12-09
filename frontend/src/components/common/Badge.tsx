import type { ReactNode } from 'react'

type BadgeTone =
  | 'confirmed'
  | 'unclear'
  | 'missing'
  | 'unverified'
  | 'neutral'
  | 'high'
  | 'medium'
  | 'low'

type BadgeProps = {
  children: ReactNode
  tone?: BadgeTone
  className?: string
}

const toneClasses: Record<BadgeTone, string> = {
  confirmed: 'bg-confirmed',
  unclear: 'bg-unclear',
  missing: 'bg-missing',
  unverified: 'bg-yellow',
  neutral: 'bg-white',
  high: 'bg-unclear',
  medium: 'bg-yellow',
  low: 'bg-confirmed',
}

export default function Badge({
  children,
  tone = 'neutral',
  className = '',
}: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1 border-2 border-ink px-2.5 py-1 text-xs font-bold uppercase tracking-wide ${toneClasses[tone]} ${className}`}
    >
      {children}
    </span>
  )
}
