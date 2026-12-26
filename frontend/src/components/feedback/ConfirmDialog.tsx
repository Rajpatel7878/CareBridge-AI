import { type ReactNode } from 'react'

interface ConfirmDialogProps {
  open: boolean
  title: string
  description?: string
  confirmLabel?: string
  cancelLabel?: string
  onConfirm: () => void
  onCancel: () => void
  children?: ReactNode
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  onConfirm,
  onCancel,
  children,
}: ConfirmDialogProps) {
  if (!open) return null
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 px-4"
    >
      <div className="w-full max-w-md rounded-[var(--cb-radius-lg)] bg-[var(--cb-surface)] p-6 shadow-[var(--cb-shadow-lg)]">
        <h2 id="confirm-dialog-title" className="text-lg font-semibold text-[var(--cb-text)]">
          {title}
        </h2>
        {description ? (
          <p className="mt-2 text-sm text-[var(--cb-text-muted)]">{description}</p>
        ) : null}
        {children}
        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] px-4 py-2 text-sm font-medium text-[var(--cb-text)] hover:bg-[var(--cb-surface-muted)]"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className="rounded-[var(--cb-radius-md)] bg-[var(--cb-primary)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--cb-primary-dark)]"
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
