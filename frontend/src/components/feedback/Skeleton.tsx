interface SkeletonProps {
  className?: string
  lines?: number
}

export function Skeleton({ className = 'h-4 w-full', lines = 1 }: SkeletonProps) {
  return (
    <div className="space-y-2" aria-hidden="true">
      {Array.from({ length: lines }).map((_, i) => (
        <div
          key={i}
          className={`animate-pulse rounded-[var(--cb-radius-sm)] bg-[var(--cb-surface-muted)] ${className}`}
        />
      ))}
    </div>
  )
}
