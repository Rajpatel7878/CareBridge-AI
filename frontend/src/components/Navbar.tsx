import { useState } from 'react'
import { HeartPulse, Menu, X, Languages } from 'lucide-react'
import { Link, NavLink } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { setLanguage } from '../i18n'

export function Navbar() {
  const { i18n, t } = useTranslation()
  const [open, setOpen] = useState(false)
  const current = i18n.language === 'hi' ? 'hi' : 'en'
  const links = [
    { to: '/', label: t('home') },
    { to: '/about', label: t('about') },
    { to: '/features', label: t('features') },
    { to: '/how-it-works', label: t('howItWorks') },
    { to: '/contact', label: t('contact') },
  ]
  return (
    <header className="border-b border-[var(--cb-border)] bg-[var(--cb-surface)]">
      <div className="mx-auto flex max-w-[var(--cb-container-xl)] items-center justify-between px-4 py-3 sm:px-6">
        <Link to="/" className="flex items-center gap-2">
          <HeartPulse className="h-6 w-6 text-[var(--cb-secondary)]" aria-hidden="true" />
          <span className="text-lg font-semibold text-[var(--cb-text)]">{t('appName')}</span>
        </Link>
        <nav
          className="hidden items-center gap-6 text-sm font-medium text-[var(--cb-text-muted)] md:flex"
          aria-label={t('accessibility.mainNavigation')}
        >
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              className={({ isActive }) =>
                isActive ? 'text-[var(--cb-primary)]' : 'hover:text-[var(--cb-text)]'
              }
            >
              {l.label}
            </NavLink>
          ))}
        </nav>
        <div className="hidden items-center gap-3 md:flex">
          <Languages size={16} className="text-[var(--cb-text-muted)]" aria-hidden="true" />
          <select
            value={current}
            onChange={(e) => setLanguage(e.target.value as 'en' | 'hi')}
            aria-label={t('switchLanguage')}
            className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white px-2 py-1 text-sm"
          >
            <option value="en">{t('english')}</option>
            <option value="hi">{t('hindi')}</option>
          </select>
          <Link
            to="/login"
            className="text-sm font-medium text-[var(--cb-text-muted)] hover:text-[var(--cb-text)]"
          >
            {t('login')}
          </Link>
          <Link
            to="/register"
            className="rounded-[var(--cb-radius-md)] bg-[var(--cb-primary)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--cb-primary-dark)]"
          >
            {t('getStarted')}
          </Link>
        </div>
        <button
          type="button"
          onClick={() => setOpen((o) => !o)}
          aria-label={open ? t('accessibility.closeMenu') : t('accessibility.openMenu')}
          className="rounded-[var(--cb-radius-md)] p-2 text-[var(--cb-text-muted)] hover:bg-[var(--cb-surface-muted)] md:hidden"
        >
          {open ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>
      {open ? (
        <div className="border-t border-[var(--cb-border)] bg-[var(--cb-surface)] px-4 py-3 md:hidden">
          <nav className="flex flex-col gap-2" aria-label={t('accessibility.mainNavigation')}>
            {links.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                onClick={() => setOpen(false)}
                className="rounded-[var(--cb-radius-md)] px-3 py-2 text-sm font-medium text-[var(--cb-text-muted)] hover:bg-[var(--cb-surface-muted)]"
              >
                {l.label}
              </NavLink>
            ))}
            <div className="mt-2 flex items-center gap-2">
              <select
                value={current}
                onChange={(e) => setLanguage(e.target.value as 'en' | 'hi')}
                aria-label={t('switchLanguage')}
                className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white px-2 py-1 text-sm"
              >
                <option value="en">{t('english')}</option>
                <option value="hi">{t('hindi')}</option>
              </select>
            </div>
            <Link
              to="/login"
              onClick={() => setOpen(false)}
              className="mt-2 rounded-[var(--cb-radius-md)] px-3 py-2 text-sm font-medium text-[var(--cb-text-muted)] hover:bg-[var(--cb-surface-muted)]"
            >
              {t('login')}
            </Link>
            <Link
              to="/register"
              onClick={() => setOpen(false)}
              className="rounded-[var(--cb-radius-md)] bg-[var(--cb-primary)] px-3 py-2 text-center text-sm font-medium text-white"
            >
              {t('getStarted')}
            </Link>
          </nav>
        </div>
      ) : null}
    </header>
  )
}

export default Navbar
