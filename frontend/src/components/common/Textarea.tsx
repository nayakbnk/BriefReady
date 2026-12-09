import type { TextareaHTMLAttributes } from 'react'

type TextareaProps = TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label: string
  hint?: string
  error?: string
}

export default function Textarea({
  id,
  label,
  hint,
  error,
  className = '',
  ...textareaProps
}: TextareaProps) {
  const textareaId = id ?? label.toLowerCase().replace(/[^a-z0-9]+/g, '-')
  const descriptionId = error ? `${textareaId}-error` : hint ? `${textareaId}-hint` : undefined

  return (
    <div className="grid gap-2">
      <label htmlFor={textareaId} className="text-sm font-bold">
        {label}
      </label>
      <textarea
        {...textareaProps}
        id={textareaId}
        aria-invalid={Boolean(error)}
        aria-describedby={descriptionId}
        className={`min-h-64 w-full resize-y border-2 border-ink bg-white px-4 py-3 leading-7 text-ink placeholder:text-ink/45 ${className}`}
      />
      {error ? (
        <p id={`${textareaId}-error`} className="text-sm font-semibold text-red-800">
          {error}
        </p>
      ) : hint ? (
        <p id={`${textareaId}-hint`} className="text-sm leading-6 text-ink/65">
          {hint}
        </p>
      ) : null}
    </div>
  )
}
