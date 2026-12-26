import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { DataTable } from '../../components/data-display/DataTable'
import { Badge } from '../../components/common/Badge'

interface Referral {
  id: string
  status: string
  notes: string | null
  created_at: string
  patient_id: string | null
  referred_doctor_id: string | null
}

export function DoctorReferralsPage() {
  const { t } = useTranslation()
  const [referrals, setReferrals] = useState<Referral[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const data = await api.get<{ items: Referral[]; total: number }>('/api/v1/referrals')
        setReferrals(data.items || [])
      } catch {
        setError('Failed to load referrals')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('referrals')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('referrals')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('referrals')} />
      <DataTable
        rows={referrals}
        getRowKey={(r) => r.id}
        emptyMessage={t('emptyState.description')}
        columns={[
          {
            key: 'status',
            header: t('patient.referralStatus'),
            render: (r) => (
              <Badge
                tone={
                  r.status === 'completed' ? 'success' : r.status === 'cancelled' ? 'error' : 'info'
                }
              >
                {r.status}
              </Badge>
            ),
          },
          {
            key: 'patient_id',
            header: t('doctor.patientId'),
            render: (r) => r.patient_id || t('na'),
          },
          { key: 'notes', header: 'Notes', render: (r) => r.notes || t('na') },
          {
            key: 'created_at',
            header: 'Date',
            render: (r) => new Date(r.created_at).toLocaleDateString(),
          },
        ]}
      />
    </PageContainer>
  )
}

export default DoctorReferralsPage
