import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { DataTable } from '../../components/data-display/DataTable'
import { Badge } from '../../components/common/Badge'

interface DoctorRow {
  id: string
  full_name: string | null
  verification_status: string
  specialization: string | null
}

export function AdminDoctorsPage() {
  const { t } = useTranslation()
  const [items, setItems] = useState<DoctorRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const r = await api.get<{ items: DoctorRow[]; total: number }>('/api/v1/admin/doctors')
        setItems(r.items)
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
        <PageHeader title={t('doctors')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }
  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('doctors')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('doctors')} />
      <DataTable
        rows={items}
        getRowKey={(r) => r.id}
        columns={[
          { key: 'full_name', header: t('auth.fullName'), render: (r) => r.full_name || t('na') },
          { key: 'specialization', header: 'Specialization', render: (r) => r.specialization || t('na') },
          {
            key: 'verification_status',
            header: t('verificationStatus.verified'),
            render: (r) => (
              <Badge tone={r.verification_status === 'verified' ? 'success' : 'warning'}>
                {r.verification_status}
              </Badge>
            ),
          },
        ]}
      />
    </PageContainer>
  )
}

export default AdminDoctorsPage