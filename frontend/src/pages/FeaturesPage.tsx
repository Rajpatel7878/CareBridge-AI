import { useTranslation } from 'react-i18next'
import { PageContainer } from '../components/layout/PageContainer'
import { PageHeader } from '../components/layout/PageHeader'
import { Card } from '../components/common/Card'
import { FileText, Stethoscope, Calendar, Brain, Building2, Users } from 'lucide-react'

const items = [
  { icon: FileText, key: 'featurePatientReports', descKey: 'featurePatientReportsDesc' },
  { icon: Stethoscope, key: 'featureDoctorReview', descKey: 'featureDoctorReviewDesc' },
  { icon: Calendar, key: 'featureAppointments', descKey: 'featureAppointmentsDesc' },
  { icon: Brain, key: 'featureAi', descKey: 'featureAiDesc' },
  { icon: Building2, key: 'featureAdmin', descKey: 'featureAdminDesc' },
  { icon: Users, key: 'featurePopulation', descKey: 'featurePopulationDesc' },
]

export function FeaturesPage() {
  const { t } = useTranslation()
  return (
    <PageContainer>
      <PageHeader title={t('features')} description={t('public.featuresIntro')} />
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((it) => (
          <Card key={it.key}>
            <it.icon className="h-6 w-6 text-[var(--cb-secondary)]" aria-hidden="true" />
            <h3 className="mt-4 text-base font-semibold text-[var(--cb-text)]">
              {t(`public.${it.key}`)}
            </h3>
            <p className="mt-2 text-sm text-[var(--cb-text-muted)]">{t(`public.${it.descKey}`)}</p>
          </Card>
        ))}
      </div>
    </PageContainer>
  )
}

export default FeaturesPage
