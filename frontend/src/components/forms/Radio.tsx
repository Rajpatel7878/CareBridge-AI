import { type InputHTMLAttributes } from 'react'

interface RadioProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
}

export function Radio({ label, id, ...rest }: RadioProps) {
  const inputId = id ?? label
  return (
    <label htmlFor={inputId} className="flex items-center gap-2 text-sm text-[var(--cb-text)]">
      <input
        id={inputId}
        type="radio"
        className="h-4 w-4 border-[var(--cb-border)] text-[var(--cb-primary)] focus:ring-[var(--cb-primary)]"
        {...rest}
      />
      <span>{label}</span>
    </label>
  )
}
