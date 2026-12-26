import { useTranslation } from 'react-i18next'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Card } from '../../components/common/Card'
import { Checkbox } from '../../components/forms/Checkbox'
import { Button } from '../../components/common/Button'

export function PatientSettingsPage() {
  const { t } = useTranslation()
  return (
    <PageContainer>
      <PageHeader title={t('settings')} />
      <Card>
        <div className="space-y-3">
          <Checkbox label={t('notifications')} />
          <Checkbox label={t('language')} />
        </div>
        <Button className="mt-4" variant="secondary">
          {t('save')}
        </Button>
      </Card>
    </PageContainer>
  )
}

export default PatientSettingsPage
