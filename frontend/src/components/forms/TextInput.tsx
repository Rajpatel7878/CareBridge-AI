import { type InputHTMLAttributes } from 'react'

interface TextInputProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  error?: string
}

export function TextInput({ label, error, id, ...rest }: TextInputProps) {
  const inputId = id ?? label
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={inputId} className="text-sm font-medium text-[var(--cb-text)]">
        {label}
      </label>
      <input
        id={inputId}
        className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white px-3 py-2 text-sm text-[var(--cb-text)] placeholder:text-[var(--cb-text-subtle)] focus:border-[var(--cb-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--cb-primary)]"
        {...rest}
      />
      {error ? (
        <p className="text-xs text-[var(--cb-error)]" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  )
}
