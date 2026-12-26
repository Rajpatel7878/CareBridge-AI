import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { DataTable } from '../../components/data-display/DataTable'
import { Badge } from '../../components/common/Badge'

interface FollowUpItem {
  id: string
  title: string
  description: string | null
  due_date: string | null
  status: string
  completed_at: string | null
}

export function PatientFollowUpsPage() {
  const { t } = useTranslation()
  const [followUps, setFollowUps] = useState<FollowUpItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const data = await api.get<{ items: FollowUpItem[]; total: number }>('/api/v1/follow-ups')
        setFollowUps(data.items || [])
      } catch {
        setError('Failed to load follow-ups')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('followUps')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('followUps')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('followUps')} />
      <DataTable
        rows={followUps}
        getRowKey={(r) => r.id}
        emptyMessage={t('emptyState.description')}
        columns={[
          {
            key: 'due_date',
            header: t('patient.followUpDate'),
            render: (r) => (r.due_date ? new Date(r.due_date).toLocaleDateString() : t('na')),
          },
          {
            key: 'status',
            header: 'Status',
            render: (r) => {
              const tone =
                r.status === 'completed' ? 'success' : r.status === 'overdue' ? 'error' : 'warning'
              return <Badge tone={tone}>{r.status}</Badge>
            },
          },
          { key: 'title', header: 'Title', render: (r) => r.title || t('na') },
          { key: 'description', header: 'Description', render: (r) => r.description || t('na') },
          {
            key: 'completed_at',
            header: 'Completed',
            render: (r) =>
              r.completed_at ? new Date(r.completed_at).toLocaleDateString() : t('na'),
          },
        ]}
      />
    </PageContainer>
  )
}

export default PatientFollowUpsPage
