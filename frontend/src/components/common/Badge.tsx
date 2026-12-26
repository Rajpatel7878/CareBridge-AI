import { type ReactNode } from 'react'

type Tone = 'neutral' | 'primary' | 'success' | 'warning' | 'error' | 'info'

interface BadgeProps {
  children: ReactNode
  tone?: Tone
  className?: string
}

const toneClasses: Record<Tone, string> = {
  neutral: 'bg-[var(--cb-surface-muted)] text-[var(--cb-text-muted)]',
  primary: 'bg-[var(--cb-primary-light)] text-[var(--cb-primary-dark)]',
  success: 'bg-[var(--cb-success-light)] text-[var(--cb-success)]',
  warning: 'bg-[var(--cb-warning-light)] text-[var(--cb-warning)]',
  error: 'bg-[var(--cb-error-light)] text-[var(--cb-error)]',
  info: 'bg-[var(--cb-info-light)] text-[var(--cb-info)]',
}

export function Badge({ children, tone = 'neutral', className = '' }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-[var(--cb-radius-full)] px-2.5 py-0.5 text-xs font-medium ${toneClasses[tone]} ${className}`}
    >
      {children}
    </span>
  )
}
