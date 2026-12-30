import { Menu, Languages } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { setLanguage } from '../../i18n'
import { Button } from '../common/Button'

interface TopNavProps {
  title: string
  onMenuClick: () => void
  showDemoBadge?: boolean
}

export function TopNav({ title, onMenuClick, showDemoBadge = true }: TopNavProps) {
  const { i18n, t } = useTranslation()
  const current = i18n.language === 'hi' ? 'hi' : 'en'
  return (
    <header className="flex h-16 items-center justify-between gap-2 border-b border-[var(--cb-border)] bg-[var(--cb-surface)] px-4">
      <div className="flex min-w-0 items-center gap-2 sm:gap-3">
        <button
          type="button"
          onClick={onMenuClick}
          aria-label={t('accessibility.openMenu')}
          className="rounded-[var(--cb-radius-md)] p-2 text-[var(--cb-text-muted)] hover:bg-[var(--cb-surface-muted)] md:hidden"
        >
          <Menu size={20} />
        </button>
        <span className="truncate text-sm font-semibold text-[var(--cb-text)] sm:text-base">
          {title}
        </span>
        {showDemoBadge ? (
          <span className="hidden shrink-0 rounded-[var(--cb-radius-full)] bg-[var(--cb-warning-light)] px-2.5 py-0.5 text-xs font-medium text-[var(--cb-warning)] sm:inline">
            {t('demoMode')}
          </span>
        ) : null}
      </div>
      <div className="flex shrink-0 items-center gap-2">
        <Languages size={18} className="text-[var(--cb-text-muted)]" aria-hidden="true" />
        <select
          value={current}
          onChange={(e) => setLanguage(e.target.value as 'en' | 'hi')}
          aria-label={t('switchLanguage')}
          className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white px-2 py-1 text-sm text-[var(--cb-text)]"
        >
          <option value="en">{t('english')}</option>
          <option value="hi">{t('hindi')}</option>
        </select>
        <Button variant="ghost" size="sm">
          {t('logout')}
        </Button>
      </div>
    </header>
  )
}
