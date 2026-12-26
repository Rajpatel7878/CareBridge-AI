import { type ReactNode } from 'react'

interface Column<T> {
  key: string
  header: string
  render?: (row: T) => ReactNode
  className?: string
}

interface DataTableProps<T> {
  columns: Column<T>[]
  rows: T[]
  getRowKey: (row: T) => string
  emptyMessage?: string
  isLoading?: boolean
}

export function DataTable<T>({
  columns,
  rows,
  getRowKey,
  emptyMessage = 'No data',
  isLoading,
}: DataTableProps<T>) {
  if (isLoading) {
    return <div className="text-sm text-[var(--cb-text-muted)]">Loading...</div>
  }
  if (rows.length === 0) {
    return <div className="text-sm text-[var(--cb-text-muted)]">{emptyMessage}</div>
  }
  return (
    <div className="overflow-x-auto rounded-[var(--cb-radius-lg)] border border-[var(--cb-border)] bg-[var(--cb-surface)]">
      <table className="min-w-full divide-y divide-[var(--cb-border)]">
        <thead className="bg-[var(--cb-surface-muted)]">
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                scope="col"
                className={`px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-[var(--cb-text-muted)] ${col.className ?? ''}`}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[var(--cb-border)]">
          {rows.map((row) => (
            <tr key={getRowKey(row)} className="hover:bg-[var(--cb-surface-muted)]">
              {columns.map((col) => (
                <td
                  key={col.key}
                  className={`px-4 py-3 text-sm text-[var(--cb-text)] ${col.className ?? ''}`}
                >
                  {col.render ? col.render(row) : (row as Record<string, ReactNode>)[col.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
