import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Card } from '../../components/common/Card'
import { Badge } from '../../components/common/Badge'
import { Button } from '../../components/common/Button'
import { Select } from '../../components/forms/Select'
import { TextInput } from '../../components/forms/TextInput'
import { Textarea } from '../../components/forms/Textarea'
import { DataTable } from '../../components/data-display/DataTable'
import { StatCard } from '../../components/data-display/StatCard'
import { ErrorState } from '../../components/feedback/ErrorState'
import { EmptyState } from '../../components/feedback/EmptyState'
import { FilterBar } from '../../components/data-display/FilterBar'
import { Pagination } from '../../components/data-display/Pagination'
import { PriorityBadge } from '../../components/priority/PriorityBadge'

interface PriorityReason {
  code: string
  description: string
  priority_level: string
  entity_type: string
  entity_id: string | null
}

interface AuditItem {
  id: string
  actor_role: string | null
  action: string
  target_id: string | null
  outcome: string
  metadata: Record<string, unknown> | null
  created_at: string
}

interface PriorityItem {
  id: string
  assessment_id: string
  patient_id: string
  patient_name?: string | null
  priority_level: string
  priority_label: string
  previous_priority_level: string | null
  reasons: PriorityReason[]
  reason_codes: string[]
  source_facts: { entity_type: string; entity_id: string }[]
  rule_id: string | null
  rule_version: string | null
  triggering_event: string | null
  assessed_at: string
  assessment_status: string
  is_override: boolean
  is_overridden: boolean
  override_reason: string | null
  overridden_by: string | null
  explanation: string | null
  score: number | null
}

interface PrioritySummary {
  by_priority: Record<string, number>
  total_current: number
  pending_report_reviews: number
  overdue_follow_ups: number
  pending_referrals: number
  coordination_backlog: number
}

interface QueueResponse {
  items: PriorityItem[]
  total: number
  limit: number
  offset: number
  summary: PrioritySummary
}

interface HistoryResponse {
  items: PriorityItem[]
  total_history: number
  audit_events: AuditItem[]
}

const PAGE_SIZE = 20

export function AdminOperationalPrioritiesPage() {
  const { t } = useTranslation()
  const [data, setData] = useState<QueueResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [priorityFilter, setPriorityFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<PriorityItem | null>(null)
  const [history, setHistory] = useState<HistoryResponse | null>(null)
  const [historyError, setHistoryError] = useState<string | null>(null)
  const [overrideLevel, setOverrideLevel] = useState('normal')
  const [overrideReason, setOverrideReason] = useState('')
  const [overrideError, setOverrideError] = useState<string | null>(null)
  const [overrideMessage, setOverrideMessage] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [recalculating, setRecalculating] = useState(false)
  const [recalcMessage, setRecalcMessage] = useState<string | null>(null)

  const loadQueue = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams()
      params.set('limit', String(PAGE_SIZE))
      params.set('offset', String((page - 1) * PAGE_SIZE))
      if (priorityFilter) params.set('priority_level', priorityFilter)
      if (statusFilter) params.set('assessment_status', statusFilter)
      if (dateFrom) params.set('date_from', dateFrom)
      if (dateTo) params.set('date_to', dateTo)
      const result = await api.get<QueueResponse>(
        `/api/v1/admin/operational-priorities?${params.toString()}`,
      )
      setData(result)
    } catch {
      setError(t('priority.loadError'))
    } finally {
      setLoading(false)
    }
  }, [page, priorityFilter, statusFilter, dateFrom, dateTo, t])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadQueue()
  }, [loadQueue])

  async function loadHistory(item: PriorityItem) {
    setHistoryError(null)
    setHistory(null)
    try {
      const result = await api.get<HistoryResponse>(
        `/api/v1/admin/operational-priorities/${item.id}/history`,
      )
      setHistory(result)
    } catch {
      setHistoryError(t('priority.loadError'))
    }
  }

  function selectItem(item: PriorityItem) {
    setSelected(item)
    setOverrideLevel(item.priority_level)
    setOverrideReason('')
    setOverrideError(null)
    setOverrideMessage(null)
    void loadHistory(item)
  }

  async function handleOverride(e: React.FormEvent) {
    e.preventDefault()
    if (!selected) return
    if (!overrideReason.trim()) {
      setOverrideError(t('priority.overrideReasonRequired'))
      return
    }
    setSubmitting(true)
    setOverrideError(null)
    setOverrideMessage(null)
    try {
      const updated = await api.post<PriorityItem>(
        `/api/v1/admin/operational-priorities/${selected.id}/override`,
        { new_priority_level: overrideLevel, reason: overrideReason.trim() },
      )
      setOverrideMessage(t('priority.overrideSuccess'))
      setSelected(updated)
      setOverrideReason('')
      await loadQueue()
      await loadHistory(updated)
    } catch (err) {
      const message =
        typeof err === 'object' && err !== null && 'message' in err
          ? String((err as { message: unknown }).message)
          : t('priority.overrideError')
      setOverrideError(message)
    } finally {
      setSubmitting(false)
    }
  }

  async function handleRecalculate() {
    setRecalculating(true)
    setRecalcMessage(null)
    setError(null)
    try {
      await api.post('/api/v1/admin/operational-priorities/recalculate', {})
      setRecalcMessage(t('priority.recalculated'))
      await loadQueue()
      if (selected) await loadHistory(selected)
    } catch {
      setError(t('priority.loadError'))
    } finally {
      setRecalculating(false)
    }
  }

  function resetFilters() {
    setPriorityFilter('')
    setStatusFilter('')
    setDateFrom('')
    setDateTo('')
    setPage(1)
  }

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1
  const summary = data?.summary

  return (
    <PageContainer>
      <PageHeader
        title={t('priority.adminTitle')}
        description={t('priority.subtitle')}
        actions={
          <Button variant="secondary" onClick={handleRecalculate} disabled={recalculating}>
            {recalculating ? t('priority.recalculating') : t('priority.recalculate')}
          </Button>
        }
      />
      <p className="mb-4 text-xs font-medium text-[var(--cb-text-muted)]" role="note">
        {t('priority.notClinical')}
      </p>

      {recalcMessage ? (
        <p className="mb-3 text-sm text-[var(--cb-success)]" role="status">
          {recalcMessage}
        </p>
      ) : null}

      {summary ? (
        <section aria-label={t('priority.summary.title')} className="mb-6">
          <h2 className="mb-2 text-sm font-semibold text-[var(--cb-text)]">
            {t('priority.summary.title')}
          </h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              title={t('priority.summary.urgent')}
              value={String(summary.by_priority.urgent ?? 0)}
            />
            <StatCard
              title={t('priority.summary.high')}
              value={String(summary.by_priority.high ?? 0)}
            />
            <StatCard
              title={t('priority.summary.normal')}
              value={String(summary.by_priority.normal ?? 0)}
            />
            <StatCard
              title={t('priority.summary.low')}
              value={String(summary.by_priority.low ?? 0)}
            />
            <StatCard
              title={t('priority.summary.pendingReportReviews')}
              value={String(summary.pending_report_reviews)}
            />
            <StatCard
              title={t('priority.summary.overdueFollowUps')}
              value={String(summary.overdue_follow_ups)}
            />
            <StatCard
              title={t('priority.summary.pendingReferrals')}
              value={String(summary.pending_referrals)}
            />
            <StatCard
              title={t('priority.summary.coordinationBacklog')}
              value={String(summary.coordination_backlog)}
            />
          </div>
        </section>
      ) : null}

      <Card title={t('priority.filterPriority')} className="mb-4">
        <FilterBar>
          <Select
            label={t('priority.filterPriority')}
            value={priorityFilter}
            onChange={(e) => {
              setPriorityFilter(e.target.value)
              setPage(1)
            }}
            options={[
              { value: '', label: t('priority.allLevels') },
              { value: 'urgent', label: t('priority.levels.urgent') },
              { value: 'high', label: t('priority.levels.high') },
              { value: 'normal', label: t('priority.levels.normal') },
              { value: 'low', label: t('priority.levels.low') },
            ]}
          />
          <Select
            label={t('priority.filterStatus')}
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value)
              setPage(1)
            }}
            options={[
              { value: '', label: t('priority.allStatuses') },
              { value: 'active', label: t('priority.statuses.active') },
              { value: 'overridden', label: t('priority.statuses.overridden') },
              { value: 'superseded', label: t('priority.statuses.superseded') },
            ]}
          />
          <TextInput
            type="date"
            label={t('priority.filterFrom')}
            value={dateFrom}
            onChange={(e) => {
              setDateFrom(e.target.value)
              setPage(1)
            }}
          />
          <TextInput
            type="date"
            label={t('priority.filterTo')}
            value={dateTo}
            onChange={(e) => {
              setDateTo(e.target.value)
              setPage(1)
            }}
          />
          <Button variant="secondary" onClick={resetFilters}>
            {t('priority.resetFilters')}
          </Button>
        </FilterBar>
      </Card>

      {loading ? (
        <p className="text-sm text-[var(--cb-text-muted)]" role="status">
          {t('loading')}
        </p>
      ) : error ? (
        <ErrorState
          title={t('priority.loadError')}
          action={
            <Button size="sm" variant="secondary" onClick={() => void loadQueue()}>
              {t('priority.retry')}
            </Button>
          }
        />
      ) : !data || data.items.length === 0 ? (
        <EmptyState title={t('priority.empty')} description={t('priority.emptyDescription')} />
      ) : (
        <>
          <DataTable
            rows={data.items}
            getRowKey={(r) => r.id}
            columns={[
              {
                key: 'patient',
                header: t('priority.patient'),
                render: (r) => (
                  <div>
                    <div>{r.patient_name ?? r.patient_id}</div>
                    <div className="text-xs text-[var(--cb-text-muted)]">{r.patient_id}</div>
                  </div>
                ),
              },
              {
                key: 'priority',
                header: t('priority.title'),
                render: (r) => <PriorityBadge level={r.priority_level} label={r.priority_label} />,
              },
              {
                key: 'reasons',
                header: t('priority.reasons'),
                render: (r) => (
                  <ul className="list-disc pl-4 text-xs">
                    {r.reasons.map((reason, idx) => (
                      <li key={`${r.id}-${idx}`}>{reason.description}</li>
                    ))}
                  </ul>
                ),
              },
              {
                key: 'status',
                header: t('priority.status'),
                render: (r) => (
                  <Badge
                    tone={
                      r.is_override
                        ? 'warning'
                        : r.assessment_status === 'active'
                          ? 'info'
                          : 'neutral'
                    }
                  >
                    {t(`priority.statuses.${r.assessment_status}`)}
                  </Badge>
                ),
              },
              {
                key: 'assessed_at',
                header: t('priority.assessedAt'),
                render: (r) => new Date(r.assessed_at).toLocaleString(),
              },
              {
                key: 'actions',
                header: '',
                render: (r) => (
                  <Button size="sm" variant="secondary" onClick={() => selectItem(r)}>
                    {t('priority.viewDetails')}
                  </Button>
                ),
              },
            ]}
          />
          <div className="mt-4">
            <Pagination
              page={page}
              totalPages={totalPages}
              onPrev={() => setPage((p) => Math.max(1, p - 1))}
              onNext={() => setPage((p) => Math.min(totalPages, p + 1))}
              prevLabel={t('previous')}
              nextLabel={t('next')}
            />
          </div>
        </>
      )}

      {selected ? (
        <div className="mt-6 grid gap-6 lg:grid-cols-2">
          <Card title={t('priority.detailTitle')}>
            <dl className="flex flex-col gap-2 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <dt className="font-medium">{t('priority.patient')}:</dt>
                <dd>{selected.patient_name ?? selected.patient_id}</dd>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <dt className="font-medium">{t('priority.title')}:</dt>
                <dd>
                  <PriorityBadge level={selected.priority_level} label={selected.priority_label} />
                </dd>
              </div>
              <div>
                <dt className="font-medium">{t('priority.reasons')}:</dt>
                <dd>
                  <ul className="mt-1 list-disc pl-5">
                    {selected.reasons.map((reason, idx) => (
                      <li key={`${selected.id}-detail-${idx}`}>
                        {reason.description}{' '}
                        <span className="text-xs text-[var(--cb-text-muted)]">({reason.code})</span>
                      </li>
                    ))}
                  </ul>
                </dd>
              </div>
              <div className="flex flex-wrap gap-2">
                <dt className="font-medium">{t('priority.rule')}:</dt>
                <dd>
                  {selected.rule_id} · {t('priority.ruleVersion')} {selected.rule_version}
                </dd>
              </div>
              <div className="flex flex-wrap gap-2">
                <dt className="font-medium">{t('priority.trigger')}:</dt>
                <dd>{selected.triggering_event ?? t('na')}</dd>
              </div>
              <div className="flex flex-wrap gap-2">
                <dt className="font-medium">{t('priority.assessedAt')}:</dt>
                <dd>{new Date(selected.assessed_at).toLocaleString()}</dd>
              </div>
              {selected.previous_priority_level ? (
                <div className="flex flex-wrap gap-2">
                  <dt className="font-medium">{t('priority.previousPriority')}:</dt>
                  <dd>{selected.previous_priority_level}</dd>
                </div>
              ) : null}
              {selected.is_override ? (
                <div className="rounded border border-[var(--cb-border)] p-2">
                  <p className="font-medium">{t('priority.overrideInfo')}</p>
                  <p className="text-sm">{selected.override_reason}</p>
                  <p className="text-xs text-[var(--cb-text-muted)]">
                    {t('priority.overrideBy')}: {selected.overridden_by ?? t('na')}
                  </p>
                </div>
              ) : null}
            </dl>

            <form className="mt-4 flex flex-col gap-3" onSubmit={handleOverride}>
              <h3 className="text-sm font-semibold text-[var(--cb-text)]">
                {t('priority.override')}
              </h3>
              <Select
                label={t('priority.overrideLevel')}
                value={overrideLevel}
                onChange={(e) => setOverrideLevel(e.target.value)}
                options={[
                  { value: 'urgent', label: t('priority.levels.urgent') },
                  { value: 'high', label: t('priority.levels.high') },
                  { value: 'normal', label: t('priority.levels.normal') },
                  { value: 'low', label: t('priority.levels.low') },
                ]}
              />
              <Textarea
                label={t('priority.overrideReason')}
                value={overrideReason}
                onChange={(e) => setOverrideReason(e.target.value)}
                placeholder={t('priority.overrideReasonPlaceholder')}
                error={overrideError ?? undefined}
              />
              <div className="flex flex-wrap items-center gap-2">
                <Button type="submit" disabled={submitting}>
                  {submitting ? t('priority.overrideSubmitting') : t('priority.overrideSubmit')}
                </Button>
                <Button type="button" variant="secondary" onClick={() => setSelected(null)}>
                  {t('close')}
                </Button>
              </div>
              {overrideMessage ? (
                <p className="text-sm text-[var(--cb-success)]" role="status">
                  {overrideMessage}
                </p>
              ) : null}
            </form>
          </Card>

          <Card title={t('priority.historyTitle')}>
            {historyError ? (
              <div>
                <p className="text-sm text-[var(--cb-error)]" role="alert">
                  {historyError}
                </p>
                <Button
                  className="mt-2"
                  size="sm"
                  variant="secondary"
                  onClick={() => void loadHistory(selected)}
                >
                  {t('priority.retry')}
                </Button>
              </div>
            ) : !history ? (
              <p className="text-sm text-[var(--cb-text-muted)]" role="status">
                {t('loading')}
              </p>
            ) : (
              <div className="flex flex-col gap-4">
                {history.items.length === 0 ? (
                  <p className="text-sm text-[var(--cb-text-muted)]">
                    {t('priority.historyEmpty')}
                  </p>
                ) : (
                  <ol className="flex flex-col gap-2 text-sm">
                    {history.items.map((item) => (
                      <li key={item.id} className="rounded border border-[var(--cb-border)] p-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <PriorityBadge level={item.priority_level} label={item.priority_label} />
                          {item.is_override ? (
                            <Badge tone="warning">{t('priority.overrideInfo')}</Badge>
                          ) : null}
                          <span className="text-xs text-[var(--cb-text-muted)]">
                            {new Date(item.assessed_at).toLocaleString()}
                          </span>
                        </div>
                        {item.previous_priority_level ? (
                          <p className="mt-1 text-xs text-[var(--cb-text-muted)]">
                            {t('priority.previousPriority')}: {item.previous_priority_level}
                          </p>
                        ) : null}
                        {item.override_reason ? (
                          <p className="mt-1 text-sm">{item.override_reason}</p>
                        ) : null}
                        <p className="mt-1 text-xs text-[var(--cb-text-muted)]">
                          {item.rule_id} · {item.rule_version} · {item.triggering_event}
                        </p>
                      </li>
                    ))}
                  </ol>
                )}
                <div>
                  <h3 className="text-sm font-semibold text-[var(--cb-text)]">
                    {t('priority.auditTrail')}
                  </h3>
                  {history.audit_events.length === 0 ? (
                    <p className="text-sm text-[var(--cb-text-muted)]">{t('priority.noAudit')}</p>
                  ) : (
                    <ul className="mt-1 flex flex-col gap-1 text-xs">
                      {history.audit_events.map((event) => (
                        <li key={event.id} className="rounded border border-[var(--cb-border)] p-2">
                          <span className="font-medium">{event.action}</span>{' '}
                          <span className="text-[var(--cb-text-muted)]">
                            {event.actor_role ?? t('priority.trigger')}: {event.target_id} ·{' '}
                            {new Date(event.created_at).toLocaleString()}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            )}
          </Card>
        </div>
      ) : (
        <p className="mt-4 text-sm text-[var(--cb-text-muted)]">{t('priority.selectPrompt')}</p>
      )}
    </PageContainer>
  )
}

export default AdminOperationalPrioritiesPage
