import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { Link } from 'react-router-dom'

type ButtonVariant = 'primary' | 'secondary' | 'quiet'

type ButtonProps = {
  children: ReactNode
  variant?: ButtonVariant
  className?: string
  to?: string
  type?: ButtonHTMLAttributes<HTMLButtonElement>['type']
  onClick?: ButtonHTMLAttributes<HTMLButtonElement>['onClick']
  disabled?: boolean
  'aria-label'?: string
}

const variantClasses: Record<ButtonVariant, string> = {
  primary: 'bg-yellow hover:bg-[#f5d875]',
  secondary: 'bg-white hover:bg-cream',
  quiet: 'border-transparent bg-transparent shadow-none hover:bg-black/5',
}

export default function Button({
  children,
  variant = 'primary',
  className = '',
  to,
  type = 'button',
  onClick,
  disabled = false,
  'aria-label': ariaLabel,
}: ButtonProps) {
  const classes = `inline-flex min-h-11 items-center justify-center gap-2 border-2 border-ink px-5 py-2.5 text-sm font-bold text-ink shadow-[3px_3px_0_0_#202020] transition-[transform,box-shadow,background-color] duration-150 hover:translate-x-0.5 hover:translate-y-0.5 hover:shadow-[2px_2px_0_0_#202020] disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:translate-x-0 disabled:hover:translate-y-0 disabled:hover:shadow-[3px_3px_0_0_#202020] ${variantClasses[variant]} ${className}`

  if (to) {
    return (
      <Link to={to} className={classes} aria-label={ariaLabel}>
        {children}
      </Link>
    )
  }

  return (
    <button
      type={type}
      className={classes}
      onClick={onClick}
      disabled={disabled}
      aria-label={ariaLabel}
    >
      {children}
    </button>
  )
}
