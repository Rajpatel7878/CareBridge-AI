import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { DataTable } from '../../components/data-display/DataTable'
import { Badge } from '../../components/common/Badge'

interface AppointmentItem {
  id: string
  scheduled_at: string | null
  appointment_status: string
  title: string | null
  doctor_id: string | null
  notes: string | null
  location: string | null
}

export function PatientAppointmentsPage() {
  const { t } = useTranslation()
  const [appointments, setAppointments] = useState<AppointmentItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const data = await api.get<{ items: AppointmentItem[]; total: number }>(
          '/api/v1/appointments',
        )
        setAppointments(data.items || [])
      } catch {
        setError('Failed to load appointments')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('appointments')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('appointments')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('appointments')} />
      <DataTable
        rows={appointments}
        getRowKey={(r) => r.id}
        emptyMessage={t('emptyState.description')}
        columns={[
          {
            key: 'scheduled_at',
            header: t('patient.appointmentDate'),
            render: (r) =>
              r.scheduled_at ? new Date(r.scheduled_at).toLocaleDateString() : t('na'),
          },
          {
            key: 'appointment_status',
            header: t('appointmentStatus.scheduled'),
            render: (r) => (
              <Badge
                tone={
                  r.appointment_status === 'completed'
                    ? 'success'
                    : r.appointment_status === 'cancelled'
                      ? 'error'
                      : 'info'
                }
              >
                {r.appointment_status}
              </Badge>
            ),
          },
          { key: 'title', header: 'Title', render: (r) => r.title || t('na') },
          {
            key: 'doctor_id',
            header: t('patient.doctor'),
            render: (r) => (r.doctor_id ? 'Dr. ' + r.doctor_id.split('-')[0] : t('na')),
          },
          {
            key: 'location',
            header: t('patient.appointmentDetails'),
            render: (r) => r.location || t('na'),
          },
        ]}
      />
    </PageContainer>
  )
}

export default PatientAppointmentsPage
