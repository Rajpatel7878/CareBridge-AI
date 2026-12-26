import { useTranslation } from 'react-i18next'
import { PageContainer } from '../components/layout/PageContainer'
import { PageHeader } from '../components/layout/PageHeader'
import { Card } from '../components/common/Card'

const steps = ['howStep1', 'howStep2', 'howStep3', 'howStep4', 'howStep5'] as const

export function HowItWorksPage() {
  const { t } = useTranslation()
  return (
    <PageContainer>
      <PageHeader title={t('public.howItWorksTitle')} />
      <ol className="space-y-4">
        {steps.map((s, idx) => (
          <li key={s}>
            <Card>
              <div className="flex items-start gap-3">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[var(--cb-primary-light)] text-[var(--cb-primary)] font-bold text-sm">
                  {idx + 1}
                </span>
                <p className="text-sm text-[var(--cb-text)]">{t(`public.${s}`)}</p>
              </div>
            </Card>
          </li>
        ))}
      </ol>
      <p className="mt-6 text-sm font-medium text-[var(--cb-warning)]">
        {t('public.aiDisclaimer')}
      </p>
    </PageContainer>
  )
}

export default HowItWorksPage
