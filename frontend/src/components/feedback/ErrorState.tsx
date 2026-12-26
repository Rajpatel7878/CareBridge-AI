import { type ReactNode } from 'react'
import { AlertCircle } from 'lucide-react'

interface ErrorStateProps {
  title?: string
  description?: string
  action?: ReactNode
}

export function ErrorState({
  title = 'Something went wrong',
  description,
  action,
}: ErrorStateProps) {
  return (
    <div className="flex flex-col items-center justify-center rounded-[var(--cb-radius-lg)] border border-[var(--cb-error-light)] bg-[var(--cb-error-light)] px-6 py-12 text-center">
      <AlertCircle className="mb-3 h-10 w-10 text-[var(--cb-error)]" aria-hidden="true" />
      <h3 className="text-base font-semibold text-[var(--cb-error)]">{title}</h3>
      {description ? (
        <p className="mt-1 max-w-md text-sm text-[var(--cb-text-muted)]">{description}</p>
      ) : null}
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  )
}
