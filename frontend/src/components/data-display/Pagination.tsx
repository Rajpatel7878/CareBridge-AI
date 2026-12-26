interface PaginationProps {
  page: number
  totalPages: number
  onPrev: () => void
  onNext: () => void
  prevLabel?: string
  nextLabel?: string
}

export function Pagination({
  page,
  totalPages,
  onPrev,
  onNext,
  prevLabel = 'Previous',
  nextLabel = 'Next',
}: PaginationProps) {
  return (
    <div className="flex items-center justify-between gap-2 text-sm">
      <button
        type="button"
        onClick={onPrev}
        disabled={page <= 1}
        className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] px-3 py-1.5 text-[var(--cb-text)] disabled:opacity-50"
      >
        {prevLabel}
      </button>
      <span className="text-[var(--cb-text-muted)]">
        Page {page} of {totalPages}
      </span>
      <button
        type="button"
        onClick={onNext}
        disabled={page >= totalPages}
        className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] px-3 py-1.5 text-[var(--cb-text)] disabled:opacity-50"
      >
        {nextLabel}
      </button>
    </div>
  )
}
