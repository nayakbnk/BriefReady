import { ArrowDown, ArrowRight, ArrowUp } from 'lucide-react'
import type { QuestionPriority } from '../../types'
import Badge from './Badge'

const priorityLabels: Record<QuestionPriority, string> = {
  high: 'High priority',
  medium: 'Medium priority',
  low: 'Low priority',
}

const priorityIcons = {
  high: ArrowUp,
  medium: ArrowRight,
  low: ArrowDown,
}

type PriorityBadgeProps = {
  priority: QuestionPriority
}

export default function PriorityBadge({ priority }: PriorityBadgeProps) {
  const Icon = priorityIcons[priority]

  return (
    <Badge tone={priority}>
      <Icon size={13} aria-hidden="true" />
      {priorityLabels[priority]}
    </Badge>
  )
}
