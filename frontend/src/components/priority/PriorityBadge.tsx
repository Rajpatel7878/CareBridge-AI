import { useTranslation } from 'react-i18next'

type PriorityLevel = 'urgent' | 'high' | 'normal' | 'low'

interface PriorityBadgeProps {
  level: string
  label?: string
}

const toneByLevel: Record<string, string> = {
  urgent: 'border-[var(--cb-error)] bg-[var(--cb-error-light)] text-[var(--cb-error)]',
  high: 'border-[var(--cb-warning)] bg-[var(--cb-warning-light)] text-[var(--cb-warning)]',
  normal: 'border-[var(--cb-info)] bg-[var(--cb-info-light)] text-[var(--cb-info)]',
  low: 'border-[var(--cb-border)] bg-[var(--cb-surface-muted)] text-[var(--cb-text-muted)]',
}

const symbolByLevel: Record<PriorityLevel, string> = {
  urgent: '!!',
  high: '!',
  normal: '=',
  low: '-',
}

export function PriorityBadge({ level, label }: PriorityBadgeProps) {
  const { t } = useTranslation()
  const key = (['urgent', 'high', 'normal', 'low'].includes(level) ? level : 'low') as PriorityLevel
  const text = label || t(`priority.levels.${key}`)
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-[var(--cb-radius-full)] border px-2.5 py-0.5 text-xs font-semibold ${
        toneByLevel[key] ?? toneByLevel.low
      }`}
      aria-label={t('priority.priorityLabelAria', { label: text })}
    >
      <span aria-hidden="true" className="font-mono">
        {symbolByLevel[key]}
      </span>
      <span>{text}</span>
    </span>
  )
}

export default PriorityBadge
