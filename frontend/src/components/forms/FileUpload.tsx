import { type ChangeEvent, useRef } from 'react'
import { Upload } from 'lucide-react'

interface FileUploadProps {
  label: string
  accept?: string
  onFileSelect: (file: File | null) => void
  helperText?: string
}

export function FileUpload({ label, accept, onFileSelect, helperText }: FileUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    onFileSelect(e.target.files?.[0] ?? null)
  }
  return (
    <div className="flex flex-col gap-1">
      <span className="text-sm font-medium text-[var(--cb-text)]">{label}</span>
      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        className="flex items-center gap-2 rounded-[var(--cb-radius-md)] border border-dashed border-[var(--cb-border)] bg-[var(--cb-surface-muted)] px-4 py-3 text-sm text-[var(--cb-text-muted)] hover:bg-[var(--cb-surface)]"
      >
        <Upload size={16} aria-hidden="true" />
        <span>Select file</span>
      </button>
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        onChange={handleChange}
        className="sr-only"
        aria-label={label}
      />
      {helperText ? <p className="text-xs text-[var(--cb-text-subtle)]">{helperText}</p> : null}
    </div>
  )
}
