import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Card } from '../../components/common/Card'
import { Badge } from '../../components/common/Badge'
import { Textarea } from '../../components/forms/Textarea'
import { Button } from '../../components/common/Button'
import { DataTable } from '../../components/data-display/DataTable'
import { StatusBadge } from '../../components/data-display/StatusBadge'
import { ReportAIPanel } from '../../components/ai/ReportAIPanel'

interface Report {
  id: string
  patient_id: string
  original_filename: string
  mime_type: string
  file_size: number
  upload_status: string
  review_status: string
  uploaded_at: string
}

export function DoctorReportsPage() {
  const { t } = useTranslation()
  const [reports, setReports] = useState<Report[]>([])
  const [selectedReport, setSelectedReport] = useState<Report | null>(null)
  const [selectedAIReport, setSelectedAIReport] = useState<Report | null>(null)
  const [reviewNotes, setReviewNotes] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    loadReports()
  }, [])

  async function loadReports() {
    try {
      setLoading(true)
      setError(null)
      const data = await api.get<{ items: Report[]; total: number }>('/api/v1/doctors/me/reports')
      setReports(data.items || [])
    } catch {
      setError('Failed to load reports')
    } finally {
      setLoading(false)
    }
  }

  async function handleReview() {
    if (!selectedReport) return
    try {
      setSubmitting(true)
      await api.post(`/api/v1/reports/${selectedReport.id}/reviews`, {
        review_status: 'reviewed',
        clinical_notes: reviewNotes,
      })
      setReviewNotes('')
      setSelectedReport(null)
      await loadReports()
    } catch {
      setError('Failed to submit review')
    } finally {
      setSubmitting(false)
    }
  }

  function handleDownload(reportId: string) {
    window.open(`/api/v1/reports/${reportId}/download`, '_blank')
  }

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('doctor.reportReviewTitle')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('doctor.reportReviewTitle')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('doctor.reportReviewTitle')} />
      <div
        className={
          selectedReport ? 'grid grid-cols-1 gap-6 xl:grid-cols-2' : 'grid grid-cols-1 gap-6'
        }
      >
        <Card title={t('doctor.originalReport')}>
          <DataTable
            rows={reports}
            getRowKey={(r) => r.id}
            emptyMessage={t('emptyState.description')}
            columns={[
              { key: 'original_filename', header: t('patient.reportName') },
              {
                key: 'uploaded_at',
                header: t('patient.uploadDate'),
                render: (r) => new Date(r.uploaded_at).toLocaleDateString(),
              },
              {
                key: 'upload_status',
                header: t('processingStatus.uploaded'),
                render: (r) => <StatusBadge status={r.upload_status} />,
              },
              {
                key: 'review_status',
                header: t('patient.doctorReview'),
                render: (r) => (
                  <Badge tone={r.review_status === 'reviewed' ? 'success' : 'warning'}>
                    {r.review_status}
                  </Badge>
                ),
              },
              {
                key: 'actions',
                header: 'Actions',
                render: (r) => (
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" variant="secondary" onClick={() => handleDownload(r.id)}>
                      {t('ai.viewOriginal')}
                    </Button>
                    <Button size="sm" variant="secondary" onClick={() => setSelectedAIReport(r)}>
                      {t('ai.openUnderstanding')}
                    </Button>
                    <Button size="sm" variant="primary" onClick={() => setSelectedReport(r)}>
                      {t('ai.review')}
                    </Button>
                  </div>
                ),
              },
            ]}
          />
        </Card>
        {selectedReport && (
          <Card title={t('doctor.doctorNotes')}>
            <p className="text-sm text-[var(--cb-text-muted)] mb-3">
              {selectedReport.original_filename}
            </p>
            <Textarea
              label={t('doctor.doctorNotes')}
              value={reviewNotes}
              onChange={(e) => setReviewNotes(e.target.value)}
              placeholder="Enter professional notes..."
            />
            <div className="mt-3 flex gap-2">
              <Button onClick={handleReview} disabled={submitting}>
                {submitting ? t('auth.submitting') : t('save')}
              </Button>
              <Button variant="secondary" onClick={() => setSelectedReport(null)}>
                {t('cancel')}
              </Button>
            </div>
          </Card>
        )}
      </div>
      {selectedAIReport ? (
        <ReportAIPanel
          reportId={selectedAIReport.id}
          role="doctor"
          reportName={selectedAIReport.original_filename}
        />
      ) : null}
    </PageContainer>
  )
}

export default DoctorReportsPage
