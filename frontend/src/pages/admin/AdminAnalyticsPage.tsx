import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { StatCard } from '../../components/data-display/StatCard'

interface Ops {
  report_count: number
  pending_report_reviews: number
  referral_status_counts: Record<string, number>
  appointment_status_counts: Record<string, number>
  followup_status_counts: Record<string, number>
  assignment_counts: { active: number; inactive: number }
  consent_counts: { granted: number; withdrawn: number }
}

export function AdminAnalyticsPage() {
  const { t } = useTranslation()
  const [data, setData] = useState<Ops | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const d = await api.get<Ops>('/api/v1/admin/operations')
        setData(d)
      } catch {
        setError(t('error'))
      } finally {
        setLoading(false)
      }
    }
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load()
  }, [t])

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.operationalAnalytics')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }
  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.operationalAnalytics')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('admin.operationalAnalytics')} />
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        <StatCard title={t('admin.pendingReportReviews')} value={String(data?.pending_report_reviews ?? 0)} />
        <StatCard title={t('reports')} value={String(data?.report_count ?? 0)} />
        <StatCard title={t('admin.activeAssignments')} value={String(data?.assignment_counts?.active ?? 0)} />
      </div>
    </PageContainer>
  )
}

export default AdminAnalyticsPage