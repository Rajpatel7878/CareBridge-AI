import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { Card } from '../common/Card'
import { Button } from '../common/Button'
import { Badge } from '../common/Badge'

interface ProcessingInfo {
  report_id: string
  ocr_status: string
  ai_status: string
  extraction_method: string | null
  error_code: string | null
  failure_reason: string | null
  has_extraction: boolean
  page_count: number | null
  extracted_text?: string | null
  extracted_text_label: string
}

interface ConsentInfo {
  status: 'required' | 'granted' | 'withdrawn'
  consent_type: string
  current: { id: string; granted_at: string | null; withdrawn_at: string | null } | null
  grantable?: boolean
}

interface AnalysisResult {
  summary: string
  document_type: string
  key_findings: { statement: string; source_page: number | null }[]
  terminology_explanations: { term: string; explanation: string }[]
  explicitly_extracted_values: {
    name: string
    value: string
    unit: string | null
    reference_range: string | null
    source_page: number | null
    source_text: string | null
  }[]
  questions_for_doctor: string[]
  missing_information: string[]
  limitations: string[]
  safety_notice: string
  source_references: { page: number | null; section: string | null; quote: string | null }[]
}

interface AnalysisRecord {
  id: string
  status: string
  analysis_mode: string
  simulated: boolean
  provider: string
  model: string
  error_category: string | null
  duration_ms: number | null
  created_at: string
  completed_at: string | null
  structured_result: AnalysisResult | null
  ai_label: string
  ai_disclaimer: string
  simulated_label: string | null
  reused?: boolean
}

interface HistoryResponse {
  items: AnalysisRecord[]
  total: number
}

interface ReportAIPanelProps {
  reportId: string
  role: 'patient' | 'doctor'
  reportName?: string
}

function isNotFound(err: unknown): boolean {
  return typeof err === 'object' && err !== null && (err as { status?: number }).status === 404
}

export function ReportAIPanel({ reportId, role, reportName }: ReportAIPanelProps) {
  const { t } = useTranslation()
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [processing, setProcessing] = useState<ProcessingInfo | null>(null)
  const [consent, setConsent] = useState<ConsentInfo | null>(null)
  const [analysis, setAnalysis] = useState<AnalysisRecord | null>(null)
  const [history, setHistory] = useState<AnalysisRecord[]>([])
  const [busy, setBusy] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  const loadAll = useCallback(async () => {
    setLoading(true)
    setLoadError(null)
    try {
      const [processingData, consentData, analysisData, historyData] = await Promise.all([
        api.get<ProcessingInfo>(`/api/v1/reports/${reportId}/processing`),
        api.get<ConsentInfo>(`/api/v1/reports/${reportId}/ai/consent`),
        api
          .get<AnalysisRecord>(`/api/v1/reports/${reportId}/ai/analysis`)
          .catch((err) => (isNotFound(err) ? null : Promise.reject(err))),
        api.get<HistoryResponse>(`/api/v1/reports/${reportId}/ai/analysis/history`),
      ])
      setProcessing(processingData)
      setConsent(consentData)
      setAnalysis(analysisData)
      setHistory(historyData.items || [])
    } catch {
      setLoadError(t('ai.loadError'))
    } finally {
      setLoading(false)
    }
  }, [reportId, t])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadAll()
  }, [loadAll])

  async function runAction(key: string, fn: () => Promise<unknown>) {
    try {
      setBusy(key)
      setActionError(null)
      await fn()
      await loadAll()
    } catch (err) {
      const message =
        typeof err === 'object' && err !== null && 'message' in err
          ? String((err as { message: unknown }).message)
          : t('ai.actionError')
      setActionError(message)
    } finally {
      setBusy(null)
    }
  }

  const handleGrant = () =>
    runAction('consent', () => api.post(`/api/v1/reports/${reportId}/ai/consent`, { agree: true }))

  const handleWithdraw = () =>
    runAction('consent', () =>
      api.post(`/api/v1/reports/${reportId}/ai/consent/withdraw`, {
        reason: 'Withdrawn by patient',
      }),
    )

  const handleExtract = () =>
    runAction('extract', () => api.post(`/api/v1/reports/${reportId}/processing/extract`))

  const handleAnalyze = () =>
    runAction('analyze', () => api.post(`/api/v1/reports/${reportId}/ai/analyze`, {}))

  if (loading) {
    return (
      <Card className="mt-6">
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </Card>
    )
  }

  if (loadError) {
    return (
      <Card className="mt-6">
        <p className="text-sm text-[var(--cb-error)]" role="alert">
          {loadError}
        </p>
        <Button className="mt-3" size="sm" variant="secondary" onClick={() => void loadAll()}>
          {t('ai.retry')}
        </Button>
      </Card>
    )
  }

  const consentStatus = consent?.status ?? 'required'
  const canAnalyze =
    role === 'patient' && consentStatus === 'granted' && !!processing?.has_extraction

  return (
    <div className="mt-6 flex flex-col gap-6">
      <Card title={t('ai.title')}>
        {reportName ? (
          <p className="mb-2 text-sm text-[var(--cb-text-muted)]">{reportName}</p>
        ) : null}
        <p className="text-sm text-[var(--cb-text)]">{t('ai.consentExplanation')}</p>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <span className="text-sm font-medium text-[var(--cb-text)]">
            {t('ai.consentStatusLabel')}:
          </span>
          <Badge
            tone={
              consentStatus === 'granted'
                ? 'success'
                : consentStatus === 'withdrawn'
                  ? 'error'
                  : 'warning'
            }
          >
            {t(`ai.consentStatus.${consentStatus}`)}
          </Badge>
        </div>
        {role === 'patient' ? (
          <div className="mt-4 flex flex-wrap gap-2">
            {consentStatus !== 'granted' ? (
              <Button size="sm" onClick={handleGrant} disabled={busy !== null}>
                {t('ai.grantConsent')}
              </Button>
            ) : (
              <Button size="sm" variant="danger" onClick={handleWithdraw} disabled={busy !== null}>
                {t('ai.withdrawConsent')}
              </Button>
            )}
          </div>
        ) : (
          <p className="mt-3 text-xs text-[var(--cb-text-muted)]">{t('ai.doctorConsentNote')}</p>
        )}
        {actionError ? (
          <p className="mt-3 text-sm text-[var(--cb-error)]" role="alert">
            {actionError}
          </p>
        ) : null}
      </Card>

      <Card title={t('ai.extractedTextTitle')}>
        <p className="mb-3 inline-block rounded bg-[var(--cb-surface-muted)] px-2 py-1 text-xs font-medium text-[var(--cb-text-muted)]">
          {t('ai.extractedTextLabel')}
        </p>
        <p className="mb-3 text-xs text-[var(--cb-text-muted)]">
          {t('ai.extractionStatusLabel')}: {processing?.ocr_status ?? 'pending'}
          {processing?.extraction_method ? ` (${processing.extraction_method})` : ''}
        </p>
        {processing?.has_extraction && processing.extracted_text ? (
          <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded border border-[var(--cb-border)] bg-white p-3 text-xs text-[var(--cb-text)]">
            {processing.extracted_text}
          </pre>
        ) : (
          <div className="text-sm text-[var(--cb-text-muted)]">
            <p>{t('ai.noExtractedText')}</p>
            {processing?.failure_reason ? (
              <p className="mt-1 text-[var(--cb-error)]">{processing.failure_reason}</p>
            ) : null}
            {role === 'patient' ? (
              <Button
                className="mt-3"
                size="sm"
                variant="secondary"
                onClick={handleExtract}
                disabled={busy !== null}
              >
                {busy === 'extract' ? t('ai.extracting') : t('ai.extractText')}
              </Button>
            ) : null}
          </div>
        )}
      </Card>

      <Card title={t('ai.explanationTitle')}>
        <p className="mb-3 inline-block rounded bg-[var(--cb-surface-muted)] px-2 py-1 text-xs font-medium text-[var(--cb-text)]">
          {t('ai.aiLabel')}
        </p>
        {role === 'patient' ? (
          <div className="mb-4">
            <Button size="sm" onClick={handleAnalyze} disabled={!canAnalyze || busy !== null}>
              {busy === 'analyze' ? t('ai.analyzing') : t('ai.requestExplanation')}
            </Button>
            {!processing?.has_extraction ? (
              <p className="mt-2 text-xs text-[var(--cb-text-muted)]">
                {t('ai.extractionRequired')}
              </p>
            ) : consentStatus !== 'granted' ? (
              <p className="mt-2 text-xs text-[var(--cb-text-muted)]">{t('ai.consentRequired')}</p>
            ) : null}
          </div>
        ) : null}

        {!analysis ? (
          <p className="text-sm text-[var(--cb-text-muted)]">{t('ai.noAnalysis')}</p>
        ) : (
          <div className="flex flex-col gap-4">
            <div className="flex flex-wrap items-center gap-2 text-xs text-[var(--cb-text-muted)]">
              <span>{t('ai.statusLabel')}:</span>
              <Badge
                tone={
                  analysis.status === 'COMPLETED'
                    ? 'success'
                    : analysis.status === 'FAILED'
                      ? 'error'
                      : 'warning'
                }
              >
                {analysis.status}
              </Badge>
              <span>
                {analysis.provider} / {analysis.model}
              </span>
            </div>

            {analysis.simulated ? (
              <p
                className="rounded border border-[var(--cb-warning,var(--cb-border))] bg-[var(--cb-surface-muted)] p-2 text-xs font-semibold text-[var(--cb-text)]"
                role="note"
              >
                {t('ai.simulatedLabel')}
              </p>
            ) : null}

            {analysis.status === 'COMPLETED' && analysis.structured_result ? (
              <>
                <p className="text-sm text-[var(--cb-text)]">
                  {analysis.structured_result.summary}
                </p>
                <section>
                  <h3 className="text-sm font-semibold text-[var(--cb-text)]">
                    {t('ai.keyFindings')}
                  </h3>
                  {analysis.structured_result.key_findings.length ? (
                    <ul className="mt-1 list-disc pl-5 text-sm text-[var(--cb-text)]">
                      {analysis.structured_result.key_findings.map((f, i) => (
                        <li key={i}>
                          {f.statement}
                          {f.source_page ? (
                            <span className="text-xs text-[var(--cb-text-muted)]">
                              {' '}
                              ({t('ai.page')} {f.source_page})
                            </span>
                          ) : null}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-[var(--cb-text-muted)]">{t('ai.none')}</p>
                  )}
                </section>
                <section>
                  <h3 className="text-sm font-semibold text-[var(--cb-text)]">
                    {t('ai.extractedValues')}
                  </h3>
                  {analysis.structured_result.explicitly_extracted_values.length ? (
                    <ul className="mt-1 list-disc pl-5 text-sm text-[var(--cb-text)]">
                      {analysis.structured_result.explicitly_extracted_values.map((v, i) => (
                        <li key={i}>
                          {v.name}: {v.value} {v.unit ?? ''}
                          {v.reference_range ? ` (${v.reference_range})` : ''}
                          {v.source_page ? ` — ${t('ai.page')} ${v.source_page}` : ''}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-[var(--cb-text-muted)]">{t('ai.none')}</p>
                  )}
                </section>
                <section>
                  <h3 className="text-sm font-semibold text-[var(--cb-text)]">
                    {t('ai.terminology')}
                  </h3>
                  {analysis.structured_result.terminology_explanations.length ? (
                    <ul className="mt-1 list-disc pl-5 text-sm text-[var(--cb-text)]">
                      {analysis.structured_result.terminology_explanations.map((item, i) => (
                        <li key={i}>
                          <strong>{item.term}:</strong> {item.explanation}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-[var(--cb-text-muted)]">{t('ai.none')}</p>
                  )}
                </section>
                <section>
                  <h3 className="text-sm font-semibold text-[var(--cb-text)]">
                    {t('ai.questionsForDoctor')}
                  </h3>
                  {analysis.structured_result.questions_for_doctor.length ? (
                    <ul className="mt-1 list-disc pl-5 text-sm text-[var(--cb-text)]">
                      {analysis.structured_result.questions_for_doctor.map((q, i) => (
                        <li key={i}>{q}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-[var(--cb-text-muted)]">{t('ai.none')}</p>
                  )}
                </section>
                {analysis.structured_result.limitations.length ? (
                  <section>
                    <h3 className="text-sm font-semibold text-[var(--cb-text)]">
                      {t('ai.limitations')}
                    </h3>
                    <ul className="mt-1 list-disc pl-5 text-sm text-[var(--cb-text)]">
                      {analysis.structured_result.limitations.map((item, i) => (
                        <li key={i}>{item}</li>
                      ))}
                    </ul>
                  </section>
                ) : null}
                {analysis.structured_result.source_references.length ? (
                  <section>
                    <h3 className="text-sm font-semibold text-[var(--cb-text)]">
                      {t('ai.sourceReferences')}
                    </h3>
                    <ul className="mt-1 list-disc pl-5 text-sm text-[var(--cb-text)]">
                      {analysis.structured_result.source_references.map((r, i) => (
                        <li key={i}>
                          {r.page ? `${t('ai.page')} ${r.page}` : t('ai.unspecifiedPage')}
                          {r.section ? ` — ${r.section}` : ''}
                        </li>
                      ))}
                    </ul>
                  </section>
                ) : null}
                <p className="rounded bg-[var(--cb-surface-muted)] p-2 text-xs text-[var(--cb-text)]">
                  {analysis.structured_result.safety_notice}
                </p>
              </>
            ) : null}

            {analysis.status === 'FAILED' ? (
              <div>
                <p className="text-sm text-[var(--cb-error)]" role="alert">
                  {t('ai.failedMessage')}
                </p>
                <p className="mt-1 text-xs text-[var(--cb-text-muted)]">
                  {t('ai.errorCategory')}: {analysis.error_category ?? 'unknown'}
                </p>
                {role === 'patient' ? (
                  <Button
                    className="mt-2"
                    size="sm"
                    variant="secondary"
                    onClick={handleAnalyze}
                    disabled={busy !== null || consentStatus !== 'granted'}
                  >
                    {t('ai.retry')}
                  </Button>
                ) : null}
              </div>
            ) : null}

            {analysis.status !== 'COMPLETED' && analysis.status !== 'FAILED' ? (
              <p className="text-sm text-[var(--cb-text-muted)]">{t('ai.inProgress')}</p>
            ) : null}
          </div>
        )}
        <p className="mt-4 text-xs text-[var(--cb-text-muted)]">{t('ai.aiDisclaimer')}</p>
      </Card>

      <Card title={t('ai.historyTitle')}>
        {history.length === 0 ? (
          <p className="text-sm text-[var(--cb-text-muted)]">{t('ai.noHistory')}</p>
        ) : (
          <ul className="flex flex-col gap-2 text-sm text-[var(--cb-text)]">
            {history.map((item) => (
              <li
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded border border-[var(--cb-border)] p-2"
              >
                <span>{new Date(item.created_at).toLocaleString()}</span>
                <span className="text-xs text-[var(--cb-text-muted)]">
                  {item.analysis_mode} · {item.provider} · {item.status}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  )
}

export default ReportAIPanel
