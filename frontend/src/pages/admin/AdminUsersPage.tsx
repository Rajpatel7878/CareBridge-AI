import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { DataTable } from '../../components/data-display/DataTable'
import { SearchField } from '../../components/data-display/SearchField'

import { Badge } from '../../components/common/Badge'

interface UserRow {
  id: string
  email: string
  role: string
  status: string
  email_verified: boolean
  created_at: string
}

export function AdminUsersPage() {
  const { t } = useTranslation()
  const [users, setUsers] = useState<UserRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  const [roleFilter, setRoleFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const params = new URLSearchParams()
        if (query) params.set('q', query)
        if (roleFilter !== 'all') params.set('role', roleFilter)
        if (statusFilter !== 'all') params.set('status', statusFilter)
        const r = await api.get<{ items: UserRow[]; total: number }>(
          `/api/v1/admin/users?${params.toString()}`
        )
        setUsers(r.items)
      } catch {
        setError(t('error'))
      } finally {
        setLoading(false)
      }
    }
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load()
  }, [query, roleFilter, statusFilter, t])

  const handleRoleChange = (e: React.ChangeEvent<HTMLSelectElement>) => setRoleFilter(e.target.value)
  const handleStatusChange = (e: React.ChangeEvent<HTMLSelectElement>) => setStatusFilter(e.target.value)

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.userManagement')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }
  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('admin.userManagement')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('admin.userManagement')} />
      <div className="mb-4">
        <SearchField value={query} onChange={setQuery} placeholder={t('search')} />
        <select
          value={roleFilter}
          onChange={handleRoleChange}
          className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white px-3 py-2 text-sm mr-2"
        >
          <option value="all">{t('all')}</option>
          <option value="patient">{t('patient')}</option>
          <option value="doctor">{t('doctor')}</option>
          <option value="admin">{t('admin')}</option>
        </select>
        <select
          value={statusFilter}
          onChange={handleStatusChange}
          className="rounded-[var(--cb-radius-md)] border border-[var(--cb-border)] bg-white px-3 py-2 text-sm"
        >
          <option value="all">{t('all')}</option>
          <option value="active">{t('active')}</option>
          <option value="inactive">{t('inactive')}</option>
          <option value="suspended">{t('suspended')}</option>
        </select>
      </div>
      <DataTable
        rows={users}
        getRowKey={(r) => r.id}
        columns={[
          { key: 'email', header: t('auth.email') },
          { key: 'role', header: t('admin.role'), render: (r) => <Badge tone="info">{r.role}</Badge> },
          {
            key: 'status',
            header: t('admin.accountStatus'),
            render: (r) => (
              <Badge tone={r.status === 'active' ? 'success' : 'warning'}>{r.status}</Badge>
            ),
          },
          {
            key: 'created_at',
            header: t('admin.registrationDate'),
            render: (r) => r.created_at.substring(0, 10),
          },
        ]}
      />
    </PageContainer>
  )
}

export default AdminUsersPage