import { NavLink } from 'react-router-dom'
import { type NavItem } from '../../types'

interface SidebarProps {
  items: NavItem[]
  title: string
  open: boolean
  onClose: () => void
}

export function Sidebar({ items, title, open, onClose }: SidebarProps) {
  return (
    <>
      {open ? (
        <div
          className="fixed inset-0 z-30 bg-black/40 md:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      ) : null}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-[var(--cb-sidebar-width)] transform border-r border-[var(--cb-border)] bg-[var(--cb-surface)] transition-transform md:static md:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
        aria-label="Sidebar navigation"
      >
        <div className="flex h-16 items-center border-b border-[var(--cb-border)] px-4">
          <span className="text-sm font-semibold text-[var(--cb-text)]">{title}</span>
        </div>
        <nav className="space-y-1 p-3">
          {items.map((item) => (
            <NavLink
              key={`${item.path}-${item.label}`}
              to={item.path}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-[var(--cb-radius-md)] px-3 py-2 text-sm font-medium transition ${
                  isActive
                    ? 'bg-[var(--cb-primary-light)] text-[var(--cb-primary-dark)]'
                    : 'text-[var(--cb-text-muted)] hover:bg-[var(--cb-surface-muted)] hover:text-[var(--cb-text)]'
                }`
              }
            >
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>
    </>
  )
}
