import type { InputHTMLAttributes } from 'react'

type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string
  error?: string
}

export default function Input({
  id,
  label,
  error,
  className = '',
  ...inputProps
}: InputProps) {
  const inputId = id ?? label.toLowerCase().replace(/[^a-z0-9]+/g, '-')

  return (
    <div className="grid gap-2">
      <label htmlFor={inputId} className="text-sm font-bold">
        {label}
      </label>
      <input
        {...inputProps}
        id={inputId}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${inputId}-error` : undefined}
        className={`min-h-12 w-full border-2 border-ink bg-white px-4 py-3 text-ink placeholder:text-ink/45 ${className}`}
      />
      {error && (
        <p id={`${inputId}-error`} className="text-sm font-semibold text-red-800">
          {error}
        </p>
      )}
    </div>
  )
}
