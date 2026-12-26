import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { DataTable } from '../../components/data-display/DataTable'
import { Badge } from '../../components/common/Badge'

interface AuditRow {
  id: string
  actor_id: string | null
  actor_role: string | null
  action: string
  target_type: string | null
  target_id: string | null
  outcome: string
  created_at: string
}

export function AdminAuditPage() {
  const { t } = useTranslation()
  const [items, setItems] = useState<AuditRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const r = await api.get<{ items: AuditRow[]; total: number }>(
          '/api/v1/admin/audit-events'
        )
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
        <PageHeader title={t('admin.auditEvents')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }
  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.auditEvents')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('admin.auditEvents')} />
      <DataTable
        rows={items}
        getRowKey={(r) => r.id}
        columns={[
          { key: 'action', header: t('admin.eventType') },
          {
            key: 'actor_role',
            header: t('admin.actorRole'),
            render: (r) => <Badge tone="info">{r.actor_role ?? ''}</Badge>,
          },
          { key: 'target_type', header: t('admin.targetCategory') },
          { key: 'created_at', header: t('admin.timestamp'), render: (r) => r.created_at.substring(0, 19) },
          { key: 'outcome', header: t('admin.actionSummary') },
        ]}
      />
    </PageContainer>
  )
}

export default AdminAuditPage