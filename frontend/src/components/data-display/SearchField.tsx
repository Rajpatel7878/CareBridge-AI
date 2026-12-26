import { Search } from 'lucide-react'

interface SearchFieldProps {
  value: string
  onChange: (value: string) => void
  placeholder?: string
  label?: string
}

export function SearchField({ value, onChange, placeholder = 'Search', label }: SearchFieldProps) {
  return (
    <div className="flex flex-col gap-1">
      {label ? <label className="text-sm font-medium text-[var(--cb-text)]">{label}</label> : null}
      <div className="relative">
        <Search
          className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--cb-text-subtle)]"
          aria-hidden="true"
        />
        <input
          type="search"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          aria-label={label ?? placeholder}
          className="w-full rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white py-2 pl-9 pr-3 text-sm text-[var(--cb-text)] placeholder:text-[var(--cb-text-subtle)] focus:border-[var(--cb-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--cb-primary)]"
        />
      </div>
    </div>
  )
}
