interface DistributionItem {
  key: string
  label: string
  count: number
}

interface DistributionListProps {
  items: DistributionItem[]
  ariaLabel: string
}

export function DistributionList({ items, ariaLabel }: DistributionListProps) {
  const max = Math.max(1, ...items.map((item) => item.count))
  return (
    <ul className="flex flex-col gap-3" aria-label={ariaLabel}>
      {items.map((item) => (
        <li key={item.key}>
          <div className="mb-1 flex items-center justify-between gap-3 text-sm">
            <span className="min-w-0 break-words text-[var(--cb-text)]">{item.label}</span>
            <span className="shrink-0 font-semibold text-[var(--cb-text)]">{item.count}</span>
          </div>
          <div
            className="h-2 w-full overflow-hidden rounded-full bg-[var(--cb-surface-muted)]"
            aria-hidden="true"
          >
            <div
              className="h-full rounded-full bg-[var(--cb-primary)]"
              style={{ width: `${item.count > 0 ? Math.max(4, (item.count / max) * 100) : 0}%` }}
            />
          </div>
        </li>
      ))}
    </ul>
  )
}

export default DistributionList
