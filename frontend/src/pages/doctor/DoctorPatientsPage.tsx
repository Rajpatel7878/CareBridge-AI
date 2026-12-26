import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { DataTable } from '../../components/data-display/DataTable'
import { SearchField } from '../../components/data-display/SearchField'
import { FilterBar } from '../../components/data-display/FilterBar'
import { Badge } from '../../components/common/Badge'

interface AssignedPatient {
  id: string
  full_name: string | null
  user_id: string
}

export function DoctorPatientsPage() {
  const { t } = useTranslation()
  const [patients, setPatients] = useState<AssignedPatient[]>([])
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const data = await api.get<AssignedPatient[]>('/api/v1/doctors/me/assigned-patients')
        setPatients(data || [])
      } catch {
        setError('Failed to load assigned patients')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  const filtered = patients.filter((p) => {
    if (query === '') return true
    const name = (p.full_name || '').toLowerCase()
    const id = p.id.toLowerCase()
    return name.includes(query.toLowerCase()) || id.includes(query.toLowerCase())
  })

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('doctor.assignedPatients')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('doctor.assignedPatients')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('doctor.assignedPatients')} />
      <FilterBar className="mb-4">
        <SearchField value={query} onChange={setQuery} placeholder={t('search')} />
      </FilterBar>
      <DataTable
        rows={filtered}
        getRowKey={(r) => r.id}
        emptyMessage={t('emptyState.description')}
        columns={[
          { key: 'id', header: t('doctor.patientId') },
          {
            key: 'full_name',
            header: t('doctor.displayName'),
            render: (r) => r.full_name || t('na'),
          },
          {
            key: 'user_id',
            header: t('doctor.assignmentStatus'),
            render: () => <Badge tone="success">active</Badge>,
          },
        ]}
      />
    </PageContainer>
  )
}

export default DoctorPatientsPage
