import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { StatCard } from '../../components/data-display/StatCard'
import { ActivityList } from '../../components/data-display/ActivityList'

interface PatientSummary {
  patient_id: string
  full_name: string | null
  report_count: number
  appointment_count: number
  unread_notifications: number
}

interface ActivityItem {
  id: string
  type: string
  title: string
  description: string
  timestamp: string
}

export function PatientOverviewPage() {
  const { t } = useTranslation()
  const [summary, setSummary] = useState<PatientSummary | null>(null)
  const [activity, setActivity] = useState<ActivityItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const [summaryData, activityData] = await Promise.all([
          api.get<PatientSummary>('/api/v1/patients/me/summary'),
          api.get<{ items: ActivityItem[]; total: number }>('/api/v1/patients/me/activity'),
        ])
        setSummary(summaryData)
        setActivity(activityData.items || [])
      } catch {
        setError('Failed to load data')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('patient.overviewTitle')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('patient.overviewTitle')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('patient.overviewTitle')} />
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title={t('patient.reportCount')} value={String(summary?.report_count ?? 0)} />
        <StatCard title={t('patient.pendingReviews')} value="0" />
        <StatCard
          title={t('patient.upcomingAppointments')}
          value={String(summary?.appointment_count ?? 0)}
        />
        <StatCard title={t('patient.pendingFollowUps')} value="0" />
      </div>
      <div className="mt-6">
        <h3 className="text-base font-semibold text-[var(--cb-text)]">
          {t('patient.recentActivity')}
        </h3>
        <ActivityList
          items={activity.map((a) => ({
            id: a.id,
            title: a.title,
            description: a.description,
            timestamp: new Date(a.timestamp).toLocaleString(),
          }))}
          emptyMessage={t('emptyState.description')}
        />
      </div>
    </PageContainer>
  )
}

export default PatientOverviewPage
