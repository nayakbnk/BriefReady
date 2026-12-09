import type { ReactNode } from 'react'

type SectionHeaderProps = {
  eyebrow?: string
  title: string
  description?: string
  action?: ReactNode
  centered?: boolean
}

export default function SectionHeader({
  eyebrow,
  title,
  description,
  action,
  centered = false,
}: SectionHeaderProps) {
  return (
    <div
      className={`flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between ${
        centered ? 'text-center sm:flex-col sm:items-center' : ''
      }`}
    >
      <div className={centered ? 'max-w-3xl' : ''}>
        {eyebrow && (
          <p className="mb-3 text-xs font-extrabold uppercase tracking-[0.18em] text-ink/65">
            {eyebrow}
          </p>
        )}
        <h2 className="text-3xl font-black leading-tight tracking-tight sm:text-4xl">
          {title}
        </h2>
        {description && (
          <p className="mt-4 max-w-2xl text-base leading-7 text-ink/70 sm:text-lg">
            {description}
          </p>
        )}
      </div>
      {action}
    </div>
  )
}
