import { useTranslation } from 'react-i18next'
import { PageContainer } from '../components/layout/PageContainer'
import { PageHeader } from '../components/layout/PageHeader'
import { Card } from '../components/common/Card'

export function AboutPage() {
  const { t } = useTranslation()
  return (
    <PageContainer>
      <PageHeader title={t('public.aboutTitle')} />
      <Card>
        <p className="text-sm leading-relaxed text-[var(--cb-text-muted)]">
          {t('public.aboutBody')}
        </p>
        <p className="mt-4 text-sm leading-relaxed text-[var(--cb-text-muted)]">
          {t('demoModeDescription')}
        </p>
      </Card>
    </PageContainer>
  )
}

export default AboutPage
