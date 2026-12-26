import { useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'

interface PasswordInputProps {
  label: string
  value: string
  onChange: (value: string) => void
  id?: string
  error?: string
  placeholder?: string
  autoComplete?: string
  required?: boolean
}

export function PasswordInput({
  label,
  value,
  onChange,
  id,
  error,
  placeholder,
  autoComplete,
  required,
}: PasswordInputProps) {
  const [show, setShow] = useState(false)
  const inputId = id ?? label
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={inputId} className="text-sm font-medium text-[var(--cb-text)]">
        {label}
      </label>
      <div className="relative">
        <input
          id={inputId}
          type={show ? 'text' : 'password'}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          autoComplete={autoComplete}
          required={required}
          className="w-full rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white px-3 py-2 pr-10 text-sm text-[var(--cb-text)] focus:border-[var(--cb-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--cb-primary)]"
        />
        <button
          type="button"
          onClick={() => setShow((s) => !s)}
          aria-label={show ? 'Hide password' : 'Show password'}
          className="absolute right-2 top-1/2 -translate-y-1/2 text-[var(--cb-text-subtle)] hover:text-[var(--cb-text)]"
        >
          {show ? <EyeOff size={16} /> : <Eye size={16} />}
        </button>
      </div>
      {error ? (
        <p className="text-xs text-[var(--cb-error)]" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  )
}
