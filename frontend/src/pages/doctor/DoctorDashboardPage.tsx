import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { StatCard } from '../../components/data-display/StatCard'
import { ActivityList } from '../../components/data-display/ActivityList'

interface DashboardStats {
  assigned_patients: number
  active_patients: number
  reports_awaiting_review: number
  reports_reviewed: number
  upcoming_appointments: number
  pending_follow_ups: number
  unread_notifications: number
}

interface ActivityItem {
  id: string
  type: string
  title: string
  description: string
  timestamp: string
}

export function DoctorDashboardPage() {
  const { t } = useTranslation()
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [activity, setActivity] = useState<ActivityItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const [statsData, activityData] = await Promise.all([
          api.get<DashboardStats>('/api/v1/doctors/me'),
          api.get<{ items: ActivityItem[]; total: number }>('/api/v1/doctors/me/activity'),
        ])
        setStats(statsData)
        setActivity(activityData.items || [])
      } catch {
        setError('Failed to load dashboard data')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('doctor.overviewTitle')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('doctor.overviewTitle')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('doctor.overviewTitle')} />
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard
          title={t('doctor.assignedPatients')}
          value={String(stats?.assigned_patients ?? 0)}
        />
        <StatCard title={t('doctor.activePatients')} value={String(stats?.active_patients ?? 0)} />
        <StatCard
          title={t('doctor.reportsAwaitingReview')}
          value={String(stats?.reports_awaiting_review ?? 0)}
        />
        <StatCard
          title={t('doctor.reviewsCompleted')}
          value={String(stats?.reports_reviewed ?? 0)}
        />
        <StatCard
          title={t('doctor.upcomingAppointments')}
          value={String(stats?.upcoming_appointments ?? 0)}
        />
        <StatCard
          title={t('doctor.pendingFollowUps')}
          value={String(stats?.pending_follow_ups ?? 0)}
        />
      </div>
      <div className="mt-6">
        <h3 className="text-base font-semibold text-[var(--cb-text)]">
          {t('doctor.recentActivity')}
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

export default DoctorDashboardPage
