import { type InputHTMLAttributes } from 'react'

interface CheckboxProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
}

export function Checkbox({ label, id, ...rest }: CheckboxProps) {
  const inputId = id ?? label
  return (
    <label htmlFor={inputId} className="flex items-center gap-2 text-sm text-[var(--cb-text)]">
      <input
        id={inputId}
        type="checkbox"
        className="h-4 w-4 rounded border-[var(--cb-border)] text-[var(--cb-primary)] focus:ring-[var(--cb-primary)]"
        {...rest}
      />
      <span>{label}</span>
    </label>
  )
}
