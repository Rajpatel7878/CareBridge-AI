import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { DataTable } from '../../components/data-display/DataTable'
import { Badge } from '../../components/common/Badge'

interface AssignmentRow {
  id: string
  patient_id: string
  doctor_id: string
  status: string
  assigned_at: string
}

export function AdminAssignmentsPage() {
  const { t } = useTranslation()
  const [items, setItems] = useState<AssignmentRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    try {
      setLoading(true)
      setError(null)
      const r = await api.get<{ items: AssignmentRow[]; total: number }>(
        '/api/v1/admin/assignments'
      )
      setItems(r.items)
    } catch {
      setError(t('error'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load()
  }, [t])

  const deactivate = async (id: string) => {
    try {
      await api.post(`/api/v1/admin/assignments/${id}/deactivate`, {})
      load()
    } catch {
      setError(t('error'))
    }
  }

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.patientAssignment')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }
  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.patientAssignment')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('admin.patientAssignment')} />
      <DataTable
        rows={items}
        getRowKey={(r) => r.id}
        columns={[
          { key: 'patient_id', header: t('patient') },
          { key: 'doctor_id', header: t('doctor') },
          {
            key: 'status',
            header: t('admin.accountStatus'),
            render: (r) => (
              <Badge tone={r.status === 'active' ? 'success' : 'warning'}>{r.status}</Badge>
            ),
          },
          {
            key: 'assigned_at',
            header: t('admin.timestamp'),
            render: (r) => r.assigned_at.substring(0, 10),
          },
          {
            key: 'id',
            header: t('actions'),
            render: (r) =>
              r.status === 'active' ? (
                <button
                  className="text-sm text-[var(--cb-error)]"
                  onClick={() => deactivate(r.id)}
                >
                  {t('cancel')}
                </button>
              ) : null,
          },
        ]}
      />
    </PageContainer>
  )
}

export default AdminAssignmentsPage