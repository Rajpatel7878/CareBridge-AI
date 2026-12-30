import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { StatCard } from '../../components/data-display/StatCard'
import { Link } from 'react-router-dom'

interface Dashboard {
  total_users: number
  total_patients: number
  total_doctors: number
  verified_doctors: number
  pending_verifications: number
  active_assignments: number
  pending_report_reviews: number
  total_appointments: number
  pending_referrals: number
  pending_followups: number
}

export function AdminOverviewPage() {
  const { t } = useTranslation()
  const [data, setData] = useState<Dashboard | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const d = await api.get<Dashboard>('/api/v1/admin/dashboard')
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
        <PageHeader title={t('admin.overviewTitle')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }
  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.overviewTitle')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('admin.overviewTitle')} />
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title={t('admin.totalPatients')} value={String(data?.total_patients ?? 0)} />
        <StatCard
          title={t('admin.totalVerifiedDoctors')}
          value={String(data?.verified_doctors ?? 0)}
        />
        <StatCard
          title={t('admin.pendingVerifications')}
          value={String(data?.pending_verifications ?? 0)}
        />
        <StatCard
          title={t('admin.activeAssignments')}
          value={String(data?.active_assignments ?? 0)}
        />
        <StatCard
          title={t('admin.pendingReportReviews')}
          value={String(data?.pending_report_reviews ?? 0)}
        />
        <StatCard title={t('admin.openReferrals')} value={String(data?.pending_referrals ?? 0)} />
        <StatCard
          title={t('admin.followUpsRequiringCoordination')}
          value={String(data?.pending_followups ?? 0)}
        />
        <StatCard title={t('admin.totalPatients')} value={String(data?.total_users ?? 0)} />
      </div>
      <div className="mt-6">
        <Link
          to="/admin/operational-priorities"
          className="inline-flex items-center rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-[var(--cb-surface)] px-4 py-2 text-sm font-medium text-[var(--cb-primary)] hover:bg-[var(--cb-surface-muted)]"
        >
          {t('priority.openQueue')}
        </Link>
      </div>
    </PageContainer>
  )
}

export default AdminOverviewPage
