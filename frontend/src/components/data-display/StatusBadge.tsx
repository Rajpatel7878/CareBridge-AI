import { Badge } from '../common/Badge'

type StatusToneMap = Record<
  string,
  'neutral' | 'primary' | 'success' | 'warning' | 'error' | 'info'
>

const processingTone: StatusToneMap = {
  uploaded: 'info',
  processing: 'warning',
  failed: 'error',
  awaitingReview: 'warning',
  reviewed: 'success',
}

interface StatusBadgeProps {
  status: string
  toneMap?: StatusToneMap
}

export function StatusBadge({ status, toneMap = processingTone }: StatusBadgeProps) {
  const tone = toneMap[status] ?? 'neutral'
  return <Badge tone={tone}>{status}</Badge>
}
