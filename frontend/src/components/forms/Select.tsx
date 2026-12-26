import { type SelectHTMLAttributes } from 'react'

interface SelectOption {
  value: string
  label: string
}

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string
  options: SelectOption[]
  error?: string
}

export function Select({ label, options, error, id, ...rest }: SelectProps) {
  const selectId = id ?? label
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={selectId} className="text-sm font-medium text-[var(--cb-text)]">
        {label}
      </label>
      <select
        id={selectId}
        className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white px-3 py-2 text-sm text-[var(--cb-text)] focus:border-[var(--cb-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--cb-primary)]"
        {...rest}
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      {error ? (
        <p className="text-xs text-[var(--cb-error)]" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  )
}
