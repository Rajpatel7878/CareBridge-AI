interface FormErrorProps {
  message?: string
}

export function FormError({ message }: FormErrorProps) {
  if (!message) return null
  return (
    <div
      role="alert"
      className="rounded-[var(--cb-radius-md)] border border-[var(--cb-error-light)] bg-[var(--cb-error-light)] px-3 py-2 text-sm text-[var(--cb-error)]"
    >
      {message}
    </div>
  )
}
