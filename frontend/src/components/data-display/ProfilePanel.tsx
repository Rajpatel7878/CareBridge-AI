import { type ReactNode } from 'react'

interface ProfileField {
  label: string
  value: ReactNode
}

interface ProfilePanelProps {
  title?: string
  fields: ProfileField[]
  actions?: ReactNode
}

export function ProfilePanel({ title = 'Profile', fields, actions }: ProfilePanelProps) {
  return (
    <div className="rounded-[var(--cb-radius-lg)] border border-[var(--cb-border)] bg-[var(--cb-surface)] p-5 shadow-[var(--cb-shadow-sm)]">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-base font-semibold text-[var(--cb-text)]">{title}</h2>
        {actions}
      </div>
      <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {fields.map((f) => (
          <div key={f.label}>
            <dt className="text-xs font-medium text-[var(--cb-text-muted)] uppercase">{f.label}</dt>
            <dd className="mt-0.5 text-sm text-[var(--cb-text)]">{f.value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
