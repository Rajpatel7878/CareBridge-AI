import { type ReactNode } from 'react'

interface ActivityItem {
  id: string
  title: string
  description?: string
  timestamp: string
  icon?: ReactNode
}

interface ActivityListProps {
  items: ActivityItem[]
  emptyMessage?: string
}

export function ActivityList({ items, emptyMessage = 'No activity' }: ActivityListProps) {
  if (items.length === 0) {
    return <p className="text-sm text-[var(--cb-text-muted)]">{emptyMessage}</p>
  }
  return (
    <ul className="space-y-3">
      {items.map((item) => (
        <li key={item.id} className="flex items-start gap-3">
          {item.icon ? <span className="mt-0.5 text-[var(--cb-primary)]">{item.icon}</span> : null}
          <div className="flex-1">
            <p className="text-sm font-medium text-[var(--cb-text)]">{item.title}</p>
            {item.description ? (
              <p className="text-sm text-[var(--cb-text-muted)]">{item.description}</p>
            ) : null}
            <p className="text-xs text-[var(--cb-text-subtle)]">{item.timestamp}</p>
          </div>
        </li>
      ))}
    </ul>
  )
}
