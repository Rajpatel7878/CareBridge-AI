import { type ReactNode } from 'react'
import { Inbox } from 'lucide-react'

interface EmptyStateProps {
  title: string
  description?: string
  action?: ReactNode
}

export function EmptyState({ title, description, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center rounded-[var(--cb-radius-lg)] border border-dashed border-[var(--cb-border)] bg-[var(--cb-surface)] px-6 py-12 text-center">
      <Inbox className="mb-3 h-10 w-10 text-[var(--cb-text-subtle)]" aria-hidden="true" />
      <h3 className="text-base font-semibold text-[var(--cb-text)]">{title}</h3>
      {description ? (
        <p className="mt-1 max-w-md text-sm text-[var(--cb-text-muted)]">{description}</p>
      ) : null}
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  )
}
