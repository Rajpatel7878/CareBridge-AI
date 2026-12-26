import { type ReactNode } from 'react'

interface TimelineItem {
  id: string
  title: string
  description?: string
  timestamp: string
  icon?: ReactNode
}

interface TimelineProps {
  items: TimelineItem[]
}

export function Timeline({ items }: TimelineProps) {
  return (
    <ol className="space-y-4">
      {items.map((item, idx) => (
        <li key={item.id} className="flex gap-3">
          <div className="flex flex-col items-center">
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[var(--cb-primary-light)] text-[var(--cb-primary)]">
              {item.icon ?? <span className="text-xs font-bold">{idx + 1}</span>}
            </span>
            {idx < items.length - 1 ? (
              <span className="mt-1 h-full w-px bg-[var(--cb-border)]" aria-hidden="true" />
            ) : null}
          </div>
          <div className="pb-4">
            <p className="text-sm font-medium text-[var(--cb-text)]">{item.title}</p>
            {item.description ? (
              <p className="text-sm text-[var(--cb-text-muted)]">{item.description}</p>
            ) : null}
            <p className="mt-1 text-xs text-[var(--cb-text-subtle)]">{item.timestamp}</p>
          </div>
        </li>
      ))}
    </ol>
  )
}
