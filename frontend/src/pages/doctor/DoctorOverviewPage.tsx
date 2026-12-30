import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { StatCard } from '../../components/data-display/StatCard'
import { ActivityList } from '../../components/data-display/ActivityList'
import { Link } from 'react-router-dom'

interface AssignedPatient {
  id: string
  full_name: string | null
  user_id: string
}

interface ActivityItem {
  id: string
  type: string
  title: string
  description: string
  timestamp: string
}

export function DoctorOverviewPage() {
  const { t } = useTranslation()
  const [assignedPatients, setAssignedPatients] = useState<AssignedPatient[]>([])
  const [reportsAwaitingReview, setReportsAwaitingReview] = useState(0)
  const [reportsTotal, setReportsTotal] = useState(0)
  const [upcomingAppointments, setUpcomingAppointments] = useState(0)
  const [pendingFollowUps, setPendingFollowUps] = useState(0)
  const [activity, setActivity] = useState<ActivityItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const [patients, reports, appointments, followUps, activityData] = await Promise.all([
          api.get<AssignedPatient[]>('/api/v1/doctors/me/assigned-patients'),
          api.get<{ items: { review_status: string }[]; total: number }>(
            '/api/v1/doctors/me/reports',
          ),
          api.get<{ items: { appointment_status: string }[]; total: number }>(
            '/api/v1/appointments',
          ),
          api.get<{ items: { status: string }[]; total: number }>('/api/v1/follow-ups'),
          api.get<{ items: ActivityItem[]; total: number }>('/api/v1/doctors/me/activity'),
        ])
        setAssignedPatients(patients || [])
        setReportsAwaitingReview(
          reports.items?.filter((r) => r.review_status === 'pending').length ?? 0,
        )
        setReportsTotal(reports.items?.length ?? 0)
        setUpcomingAppointments(
          appointments.items?.filter((a) => a.appointment_status === 'scheduled').length ?? 0,
        )
        setPendingFollowUps(followUps.items?.filter((f) => f.status === 'pending').length ?? 0)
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
        <StatCard title={t('doctor.assignedPatients')} value={String(assignedPatients.length)} />
        <StatCard title={t('doctor.reportsAwaitingReview')} value={String(reportsAwaitingReview)} />
        <StatCard
          title={t('doctor.reviewsCompleted')}
          value={String(reportsTotal - reportsAwaitingReview)}
        />
        <StatCard title={t('doctor.upcomingAppointments')} value={String(upcomingAppointments)} />
        <StatCard title={t('doctor.pendingFollowUps')} value={String(pendingFollowUps)} />
      </div>
      <div className="mt-6">
        <Link
          to="/doctor/priorities"
          className="inline-flex items-center rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-[var(--cb-surface)] px-4 py-2 text-sm font-medium text-[var(--cb-primary)] hover:bg-[var(--cb-surface-muted)]"
        >
          {t('priority.openQueue')}
        </Link>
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

export default DoctorOverviewPage
