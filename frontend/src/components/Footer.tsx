import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'

export function Footer() {
  const { t } = useTranslation()
  const year = new Date().getFullYear()
  return (
    <footer className="border-t border-[var(--cb-border)] bg-[var(--cb-surface)]">
      <div className="mx-auto max-w-[var(--cb-container-xl)] px-4 py-8 sm:px-6">
        <div className="grid gap-6 sm:grid-cols-3">
          <div>
            <p className="text-sm font-semibold text-[var(--cb-text)]">{t('appName')}</p>
            <p className="mt-1 text-sm text-[var(--cb-text-muted)]">{t('tagline')}</p>
            <p className="mt-2 text-xs text-[var(--cb-text-subtle)]">{t('contactPlaceholder')}</p>
          </div>
          <div>
            <p className="text-sm font-semibold text-[var(--cb-text)]">
              {t('public.footerProduct')}
            </p>
            <ul className="mt-2 space-y-1 text-sm text-[var(--cb-text-muted)]">
              <li>
                <Link to="/features" className="hover:text-[var(--cb-primary)]">
                  {t('features')}
                </Link>
              </li>
              <li>
                <Link to="/how-it-works" className="hover:text-[var(--cb-primary)]">
                  {t('howItWorks')}
                </Link>
              </li>
              <li>
                <Link to="/about" className="hover:text-[var(--cb-primary)]">
                  {t('about')}
                </Link>
              </li>
            </ul>
          </div>
          <div>
            <p className="text-sm font-semibold text-[var(--cb-text)]">{t('public.footerLegal')}</p>
            <ul className="mt-2 space-y-1 text-sm text-[var(--cb-text-muted)]">
              <li>
                <span className="cursor-default">{t('privacyPolicy')}</span>
              </li>
              <li>
                <span className="cursor-default">{t('terms')}</span>
              </li>
            </ul>
          </div>
        </div>
        <div className="mt-6 border-t border-[var(--cb-border)] pt-4 text-center text-xs text-[var(--cb-text-subtle)]">
          {t('copyright', { year })}
        </div>
      </div>
    </footer>
  )
}

export default Footer
