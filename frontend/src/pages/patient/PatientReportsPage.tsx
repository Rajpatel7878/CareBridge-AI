import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Button } from '../../components/common/Button'
import { Card } from '../../components/common/Card'
import { DataTable } from '../../components/data-display/DataTable'
import { StatusBadge } from '../../components/data-display/StatusBadge'
import { Badge } from '../../components/common/Badge'
import { FileUpload } from '../../components/forms/FileUpload'
import { ReportAIPanel } from '../../components/ai/ReportAIPanel'

interface Report {
  id: string
  original_filename: string
  mime_type: string
  file_size: number
  upload_status: string
  review_status: string
  document_type: string | null
  description: string | null
  uploaded_at: string
}

function getCsrfToken(): string | null {
  if (typeof document === 'undefined') return null
  const match = document.cookie.match(/(?:^|; )csrf_token=([^;]*)/)
  return match ? decodeURIComponent(match[1]) : null
}

export function PatientReportsPage() {
  const { t } = useTranslation()
  const [reports, setReports] = useState<Report[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [selectedReport, setSelectedReport] = useState<Report | null>(null)

  useEffect(() => {
    loadReports()
  }, [])

  async function loadReports() {
    try {
      setLoading(true)
      setError(null)
      const data = await api.get<{ items: Report[]; total: number }>('/api/v1/patients/me/reports')
      setReports(data.items || [])
    } catch {
      setError('Failed to load reports')
    } finally {
      setLoading(false)
    }
  }

  async function handleUpload() {
    if (!selectedFile) return
    try {
      setUploading(true)
      setUploadError(null)
      const formData = new FormData()
      formData.append('file', selectedFile)
      const csrf = getCsrfToken()
      const response = await fetch('/api/v1/reports/upload', {
        method: 'POST',
        body: formData,
        credentials: 'include',
        headers: csrf ? { 'X-CSRF-Token': csrf } : undefined,
      })
      if (!response.ok) {
        const body = await response.json().catch(() => ({}))
        throw new Error(body?.detail || 'Upload failed')
      }
      setSelectedFile(null)
      await loadReports()
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  function handleDownload(reportId: string) {
    window.open(`/api/v1/reports/${reportId}/download`, '_blank')
  }

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('reports')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('reports')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('reports')} />
      <Card className="mb-6">
        <h3 className="text-sm font-semibold text-[var(--cb-text)]">{t('uploadReport')}</h3>
        <div className="mt-3">
          <FileUpload
            label={t('upload')}
            accept=".pdf,.jpg,.jpeg,.png"
            onFileSelect={setSelectedFile}
            helperText="PDF, JPG, PNG (max 10MB)"
          />
        </div>
        {selectedFile && (
          <p className="mt-2 text-sm text-[var(--cb-text-muted)]">
            {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
          </p>
        )}
        {uploadError && <p className="mt-2 text-sm text-[var(--cb-error)]">{uploadError}</p>}
        <Button className="mt-4" onClick={handleUpload} disabled={!selectedFile || uploading}>
          {uploading ? t('auth.submitting') : t('upload')}
        </Button>
      </Card>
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
              <div className="flex gap-2">
                <Button size="sm" variant="secondary" onClick={() => handleDownload(r.id)}>
                  {t('ai.download')}
                </Button>
                <Button size="sm" variant="primary" onClick={() => setSelectedReport(r)}>
                  {t('ai.openUnderstanding')}
                </Button>
              </div>
            ),
          },
        ]}
      />
      {selectedReport ? (
        <ReportAIPanel
          reportId={selectedReport.id}
          role="patient"
          reportName={selectedReport.original_filename}
        />
      ) : null}
    </PageContainer>
  )
}

export default PatientReportsPage
