import { type TextareaHTMLAttributes } from 'react'

interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string
  error?: string
}

export function Textarea({ label, error, id, ...rest }: TextareaProps) {
  const textareaId = id ?? label
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={textareaId} className="text-sm font-medium text-[var(--cb-text)]">
        {label}
      </label>
      <textarea
        id={textareaId}
        className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white px-3 py-2 text-sm text-[var(--cb-text)] focus:border-[var(--cb-primary)] focus:outline-none focus:ring-1 focus:ring-[var(--cb-primary)]"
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
