import { useTranslation } from 'react-i18next'
import { PageContainer } from '../components/layout/PageContainer'
import { PageHeader } from '../components/layout/PageHeader'
import { Card } from '../components/common/Card'

export function ContactPage() {
  const { t } = useTranslation()
  return (
    <PageContainer>
      <PageHeader title={t('contact')} />
      <Card>
        <p className="text-sm text-[var(--cb-text-muted)]">{t('contactPlaceholder')}</p>
      </Card>
    </PageContainer>
  )
}

export default ContactPage
