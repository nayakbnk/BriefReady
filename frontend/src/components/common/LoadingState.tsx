import { LoaderCircle } from 'lucide-react'

type LoadingStateProps = {
  label?: string
}

export default function LoadingState({
  label = 'Preparing your workspace…',
}: LoadingStateProps) {
  return (
    <div
      className="flex items-center gap-3 border-2 border-ink bg-yellow/30 p-4 font-semibold"
      role="status"
    >
      <LoaderCircle className="animate-spin" size={20} aria-hidden="true" />
      <span>{label}</span>
    </div>
  )
}
