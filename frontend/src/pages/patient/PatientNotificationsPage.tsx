import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { ActivityList } from '../../components/data-display/ActivityList'

interface NotificationItem {
  id: string
  title: string
  message: string | null
  read_at: string | null
  created_at: string
}

export function PatientNotificationsPage() {
  const { t } = useTranslation()
  const [notifications, setNotifications] = useState<NotificationItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const data = await api.get<{ items: NotificationItem[]; total: number }>(
          '/api/v1/notifications',
        )
        setNotifications(data.items || [])
      } catch {
        setError('Failed to load notifications')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('notifications')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('notifications')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('notifications')} />
      <ActivityList
        items={notifications.map((n) => ({
          id: n.id,
          title: n.title,
          description: n.message || '',
          timestamp: new Date(n.created_at).toLocaleString(),
        }))}
        emptyMessage={t('emptyState.description')}
      />
      {notifications.filter((n) => !n.read_at).length > 0 && (
        <div className="mt-4">
          <p className="text-sm text-[var(--cb-text-muted)]">
            {notifications.filter((n) => !n.read_at).length} unread
          </p>
        </div>
      )}
    </PageContainer>
  )
}

export default PatientNotificationsPage
