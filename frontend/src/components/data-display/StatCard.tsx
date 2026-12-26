import { type ReactNode } from 'react'

interface StatCardProps {
  title: string
  value: string | ReactNode
  subtitle?: string
  change?: string
  className?: string
  trend?: 'up' | 'down' | 'neutral'
}

export function StatCard({ title, value, subtitle, change, className = '', trend }: StatCardProps) {
  const trendClass =
    trend === 'up'
      ? 'text-[var(--cb-success)]'
      : trend === 'down'
        ? 'text-[var(--cb-error)]'
        : 'text-[var(--cb-text-muted)]'
  const changeIcon = change ? (
    <span className={`ml-1 text-xs ${trendClass}`} title={change}>
      {trend === 'up' ? '▲' : trend === 'down' ? '▼' : '•'}
    </span>
  ) : null
  return (
    <div
      className={`rounded-[var(--cb-radius-lg)] border border-[var(--cb-border)] bg-[var(--cb-surface)] p-4 shadow-[var(--cb-shadow-sm)] ${className}`}
    >
      <p className="text-xs font-medium text-[var(--cb-text-muted)] uppercase">{title}</p>
      <p className="mt-1 text-2xl font-bold text-[var(--cb-text)]">{value}</p>
      {subtitle ? <p className="mt-0.5 text-sm text-[var(--cb-text-muted)]">{subtitle}</p> : null}
      {changeIcon}
    </div>
  )
}
