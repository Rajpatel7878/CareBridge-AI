import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Card } from '../../components/common/Card'

interface Settings {
  app_name: string
  app_version: string
  environment: string
  cookie_secure: boolean
  cookie_samesite: string
  max_upload_size_mb: number
  allowed_mime_types: string[]
  note: string
}

export function AdminSettingsPage() {
  const { t } = useTranslation()
  const [data, setData] = useState<Settings | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const d = await api.get<Settings>('/api/v1/admin/settings')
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
        <PageHeader title={t('settings')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }
  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('settings')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('settings')} />
      <Card>
        <p className="text-sm text-[var(--cb-text)]">{data?.app_name} v{data?.app_version}</p>
        <p className="text-sm text-[var(--cb-text-muted)]">{data?.environment}</p>
        <p className="text-sm text-[var(--cb-text-muted)]">{data?.note}</p>
      </Card>
    </PageContainer>
  )
}

export default AdminSettingsPage