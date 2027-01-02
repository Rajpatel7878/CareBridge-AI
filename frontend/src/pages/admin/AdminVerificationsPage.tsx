import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Card } from '../../components/common/Card'
import { Button } from '../../components/common/Button'
import { Badge } from '../../components/common/Badge'

interface DoctorRow {
  id: string
  full_name: string | null
  verification_status: string
  specialization: string | null
}

export function AdminVerificationsPage() {
  const { t } = useTranslation()
  const [doctors, setDoctors] = useState<DoctorRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const r = await api.get<{ items: DoctorRow[]; total: number }>(
        '/api/v1/admin/doctors?verification_status=pending',
      )
      setDoctors(r.items)
    } catch {
      setError(t('error'))
    } finally {
      setLoading(false)
    }
  }, [t])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load()
  }, [load])

  const verify = async (id: string) => {
    try {
      await api.post(`/api/v1/admin/doctors/${id}/verify`, {})
      load()
    } catch {
      setError(t('error'))
    }
  }

  const reject = async (id: string) => {
    try {
      await api.post(`/api/v1/admin/doctors/${id}/reject`, { reason: 'Rejected by admin' })
      load()
    } catch {
      setError(t('error'))
    }
  }

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.doctorVerification')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }
  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.doctorVerification')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('admin.doctorVerification')} />
      {doctors.length === 0 && (
        <p className="text-sm text-[var(--cb-text-muted)]">{t('emptyState.description')}</p>
      )}
      {doctors.map((d) => (
        <Card key={d.id} className="mb-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-[var(--cb-text)]">{d.full_name}</p>
              <p className="text-sm text-[var(--cb-text-muted)]">{d.specialization}</p>
            </div>
            <Badge tone="warning">{d.verification_status}</Badge>
          </div>
          <div className="mt-3 flex gap-2">
            <Button size="sm" onClick={() => verify(d.id)}>
              {t('confirm')}
            </Button>
            <Button size="sm" variant="secondary" onClick={() => reject(d.id)}>
              {t('cancel')}
            </Button>
          </div>
        </Card>
      ))}
    </PageContainer>
  )
}

export default AdminVerificationsPage
