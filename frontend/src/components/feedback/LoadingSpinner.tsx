import { Loader2 } from 'lucide-react'

interface LoadingSpinnerProps {
  label?: string
  size?: number
}

export function LoadingSpinner({ label = 'Loading', size = 20 }: LoadingSpinnerProps) {
  return (
    <div
      className="flex items-center gap-2 text-sm text-[var(--cb-text-muted)]"
      role="status"
      aria-live="polite"
    >
      <Loader2 className="animate-spin" size={size} aria-hidden="true" />
      <span>{label}</span>
    </div>
  )
}
