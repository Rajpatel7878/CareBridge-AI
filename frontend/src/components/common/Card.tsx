import { type ReactNode } from 'react'

interface CardProps {
  children: ReactNode
  className?: string
  title?: string
}

export function Card({ children, className = '', title }: CardProps) {
  return (
    <section
      className={`rounded-[var(--cb-radius-lg)] border border-[var(--cb-border)] bg-[var(--cb-surface)] p-5 shadow-[var(--cb-shadow-sm)] ${className}`}
    >
      {title ? (
        <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">{title}</h2>
      ) : null}
      {children}
    </section>
  )
}
